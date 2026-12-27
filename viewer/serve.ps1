# Zero-dependency local HTTP server for the Re:Zero Lost in Memories viewer.
# Uses Windows' built-in .NET TcpListener (no Node.js, no Python, no admin rights).
# Serves pre-built app files from .\dist\ and game assets from .\public\, with
# HTTP Range (206 Partial Content) support for OGG audio and WebM movie seeking.
param(
  [int]$Port = 5180,
  [switch]$NoOpen,
  # for a phone on the same home network: listens on this computer's address there instead of 127.0.0.1 (telefon.bat)
  [switch]$Lan,
  # where the saves' file goes; Documents\Rezelos when not given
  [string]$Saves
)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$dist = Join-Path $root 'dist'
$pub  = Join-Path $root 'public'

if (-not (Test-Path (Join-Path $dist 'index.html'))) {
  Write-Host 'Missing viewer\dist\index.html. Run "npm run build" in viewer\ first.' -ForegroundColor Red
  exit 1
}
if (-not (Test-Path (Join-Path $pub 'data\index.json'))) {
  Write-Host 'Missing viewer\public\data\index.json. Copy the full viewer\ folder including public\.' -ForegroundColor Red
  exit 1
}

$code = @'
using System;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Text;
using System.Threading;

public sealed class RezelosServer : IDisposable {
  private readonly string _dist;
  private readonly string _pub;
  private readonly TcpListener _listener;
  private volatile bool _running = true;

  private static readonly Dictionary<string, string> Mime = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase) {
    { ".html", "text/html; charset=utf-8" },
    { ".js",   "application/javascript; charset=utf-8" },
    { ".mjs",  "application/javascript; charset=utf-8" },
    { ".css",  "text/css; charset=utf-8" },
    { ".json", "application/json; charset=utf-8" },
    { ".png",  "image/png" },
    { ".jpg",  "image/jpeg" },
    { ".jpeg", "image/jpeg" },
    { ".webp", "image/webp" },
    { ".svg",  "image/svg+xml" },
    { ".ico",  "image/x-icon" },
    { ".ogg",  "audio/ogg" },
    { ".mp3",  "audio/mpeg" },
    { ".wav",  "audio/wav" },
    { ".webm", "video/webm" },
    { ".mp4",  "video/mp4" },
    { ".fnt",  "text/xml; charset=utf-8" },
    { ".xml",  "text/xml; charset=utf-8" },
    { ".wasm", "application/wasm" },
    { ".moc3", "application/octet-stream" },
  };

  public int Port { get; private set; }

  // the player's saves as a file (src/saves.js); null: not kept here (telefon.bat, where others on the network could write)
  private readonly string _saves;
  private readonly object _saving = new object();
  private const int MaxSave = 16 * 1024 * 1024, KeptDays = 14;
  private readonly bool _cache;      // over Wi-Fi: let the browser keep the pictures, models and sounds for a day

  public RezelosServer(string dist, string pub, int startPort, IPAddress address, bool cache, string saves) {
    _cache = cache;
    _saves = string.IsNullOrEmpty(saves) ? null : Path.GetFullPath(saves);
    _dist = Path.GetFullPath(dist);
    _pub  = Path.GetFullPath(pub);
    Exception last = null;
    for (int p = startPort; p < startPort + 20; p++) {
      try {
        var l = new TcpListener(address, p);
        l.Start(128);
        _listener = l;
        Port = p;
        return;
      } catch (Exception ex) { last = ex; }
    }
    throw new Exception("Could not bind any port starting at " + startPort, last);
  }

  public void StartBackground() {
    int workers, io;
    ThreadPool.GetMinThreads(out workers, out io);
    ThreadPool.SetMinThreads(Math.Max(workers, 48), io);      // a browser's idle connections hold a thread each
    var t = new Thread(AcceptLoop) { IsBackground = true };
    t.Start();
  }

  private void AcceptLoop() {
    while (_running) {
      try {
        var client = _listener.AcceptTcpClient();
        ThreadPool.QueueUserWorkItem(_ => Handle(client));
      } catch {
        if (!_running) break;
      }
    }
  }

  private string ResolveFile(string urlPath) {
    string rel = urlPath.Split('?')[0];
    try { rel = Uri.UnescapeDataString(rel); } catch { return null; }
    if (rel == "/" || rel == "") rel = "/index.html";
    rel = rel.TrimStart('/').Replace('/', Path.DirectorySeparatorChar);
    if (rel.Contains("..")) return null;
    foreach (var baseDir in new[] { _dist, _pub }) {
      string full = Path.GetFullPath(Path.Combine(baseDir, rel));
      if (!full.StartsWith(baseDir + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase)
          && !string.Equals(full, baseDir, StringComparison.OrdinalIgnoreCase)) continue;
      if (File.Exists(full)) return full;
    }
    return null;
  }

  private void Handle(TcpClient client) {
    using (client) {
      client.ReceiveTimeout = 10000;
      client.SendTimeout = 30000;
      try {
        using (var ns = client.GetStream())
        using (var reader = new BufferedStream(ns, 4096)) {
          string reqLine = ReadLine(reader);
          if (string.IsNullOrEmpty(reqLine)) return;
          var parts = reqLine.Split(' ');
          if (parts.Length < 2) return;
          string method = parts[0], urlPath = parts[1];
          string rangeHeader = null, line;
          var headers = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
          while (!string.IsNullOrEmpty(line = ReadLine(reader))) {
            int colon = line.IndexOf(':');
            if (colon > 0) headers[line.Substring(0, colon)] = line.Substring(colon + 1).Trim();
          }
          headers.TryGetValue("Range", out rangeHeader);
          if (_saves != null && urlPath.Split('?')[0] == "/kayit") {
            Saves(ns, reader, method, headers);
            return;
          }
          if (method != "GET" && method != "HEAD") {
            WriteStatus(ns, "405 Method Not Allowed", 0, "text/plain", null);
            return;
          }
          string file = ResolveFile(urlPath);
          if (file == null) {
            WriteStatus(ns, "404 Not Found", 0, "text/plain", null);
            return;
          }
          string ext = Path.GetExtension(file);
          string ctype;
          if (!Mime.TryGetValue(ext, out ctype)) ctype = "application/octet-stream";
          var fi = new FileInfo(file);
          long total = fi.Length;
          long start = 0, end = total - 1;
          bool partial = false;
          if (!string.IsNullOrEmpty(rangeHeader) && rangeHeader.StartsWith("bytes=")) {
            var spec = rangeHeader.Substring(6).Split(',')[0].Split('-');
            if (spec.Length == 2) {
              long s, e;
              bool hasS = long.TryParse(spec[0], out s);
              bool hasE = long.TryParse(spec[1], out e);
              if (hasS) { start = s; end = hasE ? Math.Min(e, total - 1) : total - 1; }
              else if (hasE) { start = Math.Max(0, total - e); end = total - 1; }
              if (start >= total || start > end) {
                var h416 = Encoding.ASCII.GetBytes(
                  "HTTP/1.1 416 Range Not Satisfiable\r\nContent-Range: bytes */" + total +
                  "\r\nContent-Length: 0\r\nConnection: close\r\n\r\n");
                ns.Write(h416, 0, h416.Length);
                return;
              }
              partial = true;
            }
          }
          long len = total == 0 ? 0 : (end - start + 1);
          string extra = partial ? ("Content-Range: bytes " + start + "-" + end + "/" + total + "\r\n") : null;
          WriteStatus(ns, partial ? "206 Partial Content" : "200 OK", len, ctype, extra, Keeps(file));
          if (method == "HEAD" || len == 0) return;
          using (var fs = new FileStream(file, FileMode.Open, FileAccess.Read, FileShare.ReadWrite, 65536)) {
            if (start > 0) fs.Seek(start, SeekOrigin.Begin);
            var buf = new byte[65536];
            long left = len;
            while (left > 0) {
              int n = fs.Read(buf, 0, (int)Math.Min(buf.Length, left));
              if (n <= 0) break;
              ns.Write(buf, 0, n);
              left -= n;
            }
          }
        }
      } catch { }
    }
  }

  private static string ReadLine(Stream s) {
    var sb = new StringBuilder();
    for (int c; (c = s.ReadByte()) >= 0; ) {
      if (c == '\n') return sb.ToString();
      if (c != '\r') sb.Append((char)c);
      if (sb.Length > 16384) return null;
    }
    return null;
  }

  // GET: {"folder": ..., "data": the file or null}. POST: the file's new content. Only the game's own page gets here: the
  // header cannot be sent by another site's page without this server's leave (it gives none), and the address asked for must
  // be this computer's own name for itself (a foreign name made to point here is not).
  private void Saves(NetworkStream ns, Stream body, string method, Dictionary<string, string> headers) {
    string host, origin, mark, length;
    headers.TryGetValue("Host", out host);
    headers.TryGetValue("Origin", out origin);
    bool own = host == "127.0.0.1:" + Port || host == "localhost:" + Port;
    if (!own || !headers.TryGetValue("X-Rezelos", out mark) || (origin != null && origin != "http://" + host)) {
      WriteStatus(ns, "403 Forbidden", 0, "text/plain", null);
      return;
    }
    string file = Path.Combine(_saves, "kayitlar.json");
    byte[] answer;
    if (method == "GET") {
      if (!CanWrite()) {
        WriteStatus(ns, "404 Not Found", 0, "text/plain", null);
        return;
      }
      lock (_saving) {
        string data = File.Exists(file) ? File.ReadAllText(file, Encoding.UTF8).Trim() : "";
        if (!data.StartsWith("{") || !data.EndsWith("}")) data = "null";
        string folder = _saves.Replace("\\", "\\\\").Replace("\"", "\\\"");
        answer = Encoding.UTF8.GetBytes("{\"folder\":\"" + folder + "\",\"data\":" + data + "}");
      }
    } else if (method == "POST") {
      int n;
      if (!headers.TryGetValue("Content-Length", out length) || !int.TryParse(length, out n) || n < 2 || n > MaxSave) {
        WriteStatus(ns, "413 Payload Too Large", 0, "text/plain", null);
        return;
      }
      var buf = new byte[n];
      for (int got = 0; got < n; ) {
        int k = body.Read(buf, got, n - got);
        if (k <= 0) return;                                    // the page closed halfway: the file stays as it was
        got += k;
      }
      if (buf[0] != '{' || buf[n - 1] != '}' || Encoding.UTF8.GetString(buf, 0, Math.Min(n, 200)).IndexOf("rezelos-kayit") < 0) {
        WriteStatus(ns, "400 Bad Request", 0, "text/plain", null);
        return;
      }
      try {
        lock (_saving) Store(file, buf);
      } catch (Exception) {
        WriteStatus(ns, "500 Internal Server Error", 0, "text/plain", null);
        return;
      }
      answer = Encoding.UTF8.GetBytes("{\"ok\":true}");
    } else {
      WriteStatus(ns, "405 Method Not Allowed", 0, "text/plain", null);
      return;
    }
    WriteStatus(ns, "200 OK", answer.Length, "application/json; charset=utf-8", "X-Rezelos: 1\r\n");
    ns.Write(answer, 0, answer.Length);
  }

  // Windows can refuse a program the Documents folder (controlled folder access), a disk can be full: then the page keeps the
  // saves to itself and does not say they are here
  private bool CanWrite() {
    try {
      Directory.CreateDirectory(_saves);
      string probe = Path.Combine(_saves, ".deneme");
      File.WriteAllText(probe, "1");
      File.Delete(probe);
      return true;
    } catch (Exception) { return false; }
  }

  // written beside it and put in its place, so that it is never half a file; the last one of each earlier day is kept in yedek
  private void Store(string file, byte[] content) {
    Directory.CreateDirectory(_saves);
    string tmp = file + ".tmp";
    File.WriteAllBytes(tmp, content);
    if (!File.Exists(file)) { File.Move(tmp, file); return; }
    var day = File.GetLastWriteTime(file).Date;
    if (day < DateTime.Now.Date) {
      string old = Path.Combine(_saves, "yedek");
      Directory.CreateDirectory(old);
      File.Copy(file, Path.Combine(old, "kayitlar-" + day.ToString("yyyy-MM-dd") + ".json"), true);
      var kept = Directory.GetFiles(old, "kayitlar-????-??-??.json");
      Array.Sort(kept, StringComparer.Ordinal);
      for (int i = 0; i < kept.Length - KeptDays; i++) File.Delete(kept[i]);
    }
    File.Replace(tmp, file, null);
  }

  private bool Keeps(string file) {
    return _cache && file.StartsWith(_pub + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase)
      && !file.StartsWith(Path.Combine(_pub, "data") + Path.DirectorySeparatorChar, StringComparison.OrdinalIgnoreCase);
  }

  private static void WriteStatus(NetworkStream ns, string status, long len, string ctype, string extra, bool keep = false) {
    var sb = new StringBuilder();
    sb.Append("HTTP/1.1 ").Append(status).Append("\r\n");
    sb.Append("Content-Type: ").Append(ctype).Append("\r\n");
    sb.Append("Content-Length: ").Append(len).Append("\r\n");
    sb.Append("Accept-Ranges: bytes\r\n");
    sb.Append(keep ? "Cache-Control: private, max-age=86400\r\n" : "Cache-Control: no-cache\r\n");
    if (extra != null) sb.Append(extra);
    sb.Append("Connection: close\r\n\r\n");
    var bytes = Encoding.ASCII.GetBytes(sb.ToString());
    ns.Write(bytes, 0, bytes.Length);
  }

  public void Dispose() {
    _running = false;
    try { _listener.Stop(); } catch { }
  }
}
'@

if (-not ('RezelosServer' -as [type])) {
  Add-Type -TypeDefinition $code -Language CSharp
}

$address = '127.0.0.1'
if ($Lan) {
  # the address on the network that leads out (Wi-Fi or cable), a private one only: never one the internet can reach
  $address = Get-NetIPConfiguration | Where-Object { $_.IPv4DefaultGateway } | ForEach-Object { $_.IPv4Address.IPAddress } |
    Where-Object { $_ -match '^(192\.168\.|10\.|172\.(1[6-9]|2\d|3[01])\.)' } | Select-Object -First 1
  if (-not $address) {
    Write-Host 'Ev agi bulunamadi. Bilgisayari Wi-Fi ya da kabloyla modeme baglayip yeniden deneyin.' -ForegroundColor Red
    exit 1
  }
}
# the saves' file: in Documents, where a new version of the game finds it too (not for telefon.bat: the phone keeps its own)
if ($Lan) {
  $Saves = ''
} elseif (-not $Saves) {
  $documents = [Environment]::GetFolderPath('MyDocuments')
  if ($documents) { $Saves = Join-Path $documents 'Rezelos' }
}
$server = New-Object RezelosServer($dist, $pub, $Port, [System.Net.IPAddress]::Parse($address), [bool]$Lan, $Saves)
$server.StartBackground()
$url = "http://${address}:$($server.Port)/"

if ($Lan) {
  Write-Host ''
  Write-Host '  TELEFON MODU' -ForegroundColor Cyan
  Write-Host ''
  Write-Host '  1. Telefonu bu bilgisayarla ayni Wi-Fi agina baglayin.'
  Write-Host '  2. Telefonda Chrome ile su adresi acin:'
  Write-Host ''
  Write-Host "       $url" -ForegroundColor Yellow
  Write-Host ''
  Write-Host "     Akicilik olcumu icin:  ${url}?fps=1"
  Write-Host ''
  Write-Host '  Oynarken bu pencereyi kapatmayin; kapatinca telefon modu da kapanir.'
  Write-Host '  Yalnizca guvendiginiz bir agda (ev) acin: agdaki herkes oyunu gorebilir.'
  Write-Host ''
  $NoOpen = $true
} else {

Write-Host "Re:Zero Lost in Memories running at $url" -ForegroundColor Cyan
Write-Host "Keep this window open while playing. Press Ctrl+C or close this window to stop."
Write-Host ""
}

if (-not $NoOpen) {
  $chrome = @(
    "$env:ProgramFiles\Google\Chrome\Application\chrome.exe",
    "${env:ProgramFiles(x86)}\Google\Chrome\Application\chrome.exe",
    "$env:LocalAppData\Google\Chrome\Application\chrome.exe"
  ) | Where-Object { Test-Path $_ } | Select-Object -First 1
  if ($chrome) {
    Start-Process -FilePath $chrome -ArgumentList $url
  } else {
    Start-Process $url
  }
}

try {
  while ($true) { Start-Sleep -Seconds 1 }
} finally {
  $server.Dispose()
}
