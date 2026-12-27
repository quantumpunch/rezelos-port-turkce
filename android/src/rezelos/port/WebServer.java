package rezelos.port;

import android.content.res.AssetManager;

import java.io.BufferedInputStream;
import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.FileNotFoundException;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.net.SocketTimeoutException;
import java.net.URLDecoder;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Locale;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

/**
 * The game's files over http on 127.0.0.1, as serve.ps1 gives them on a computer: the app's own (assets/www) first, then the media
 * file. A server rather than WebView's request hook, whose ranges sound and clips cannot rely on. The port is fixed: the saves
 * (localStorage) belong to the address.
 */
final class WebServer {
    static final int PORT = 38471;
    static final String ADDRESS = "http://127.0.0.1:" + PORT + "/";

    private static final HashMap<String, String> TYPES = new HashMap<>();
    static {
        String[] t = {"html", "text/html; charset=utf-8", "js", "application/javascript; charset=utf-8", "css", "text/css; charset=utf-8",
            "json", "application/json; charset=utf-8", "png", "image/png", "jpg", "image/jpeg", "webp", "image/webp", "ogg", "audio/ogg",
            "webm", "video/webm", "fnt", "text/xml; charset=utf-8", "xml", "text/xml; charset=utf-8"};
        for (int i = 0; i < t.length; i += 2) TYPES.put(t[i], t[i + 1]);
    }

    private final AssetManager assets;
    private final ServerSocket socket;
    private final ExecutorService threads = Executors.newCachedThreadPool();
    volatile PackFile pack;

    WebServer(AssetManager assets) throws IOException {
        this.assets = assets;
        socket = new ServerSocket();
        socket.setReuseAddress(true);
        socket.bind(new InetSocketAddress(InetAddress.getByAddress(new byte[] {127, 0, 0, 1}), PORT), 64);
        Thread t = new Thread(this::accept, "server");
        t.setDaemon(true);
        t.start();
    }

    void stop() {
        try { socket.close(); } catch (IOException ignored) { }
        threads.shutdownNow();
    }

    private void accept() {
        while (!socket.isClosed()) {
            try {
                Socket s = socket.accept();
                threads.execute(() -> serve(s));
            } catch (IOException | RuntimeException ignored) { }
        }
    }

    private void serve(Socket s) {
        try (Socket client = s) {
            client.setSoTimeout(30000);
            client.setTcpNoDelay(true);
            InputStream in = new BufferedInputStream(client.getInputStream(), 8192);
            OutputStream out = client.getOutputStream();
            while (answer(in, out)) { }
        } catch (SocketTimeoutException ignored) {              // an idle connection
        } catch (IOException | RuntimeException ignored) {      // the page left while a file was on its way
        }
    }

    private static String line(InputStream in) throws IOException {
        StringBuilder b = new StringBuilder();
        for (int c; (c = in.read()) >= 0; ) {
            if (c == '\n') return b.toString();
            if (c != '\r') b.append((char) c);
            if (b.length() > 16384) throw new IOException("a line too long");
        }
        return null;
    }

    /** One request; true when the connection stays open for the next. */
    private boolean answer(InputStream in, OutputStream out) throws IOException {
        String first = line(in);
        if (first == null || first.isEmpty()) return false;
        String range = null;
        boolean keep = true;
        for (String h; (h = line(in)) != null && !h.isEmpty(); ) {
            String low = h.toLowerCase(Locale.ROOT);
            if (low.startsWith("range:")) range = low.substring(6).trim();
            else if (low.startsWith("connection:") && low.contains("close")) keep = false;
        }
        String[] parts = first.split(" ");
        boolean head = parts[0].equals("HEAD");
        if (parts.length < 2 || !(head || parts[0].equals("GET"))) {
            headers(out, "405 Method Not Allowed", 0, "text/plain", null);
            return false;
        }
        String path = parts[1];
        int query = path.indexOf('?');
        if (query >= 0) path = path.substring(0, query);
        path = URLDecoder.decode(path.replace("+", "%2B"), "UTF-8").replaceFirst("^/+", "");
        if (path.isEmpty()) path = "index.html";

        long total;
        PackFile.Entry entry = null;
        byte[] own = path.contains("..") ? null : asset(path);
        if (own != null) total = own.length;
        else {
            PackFile p = pack;
            entry = p == null ? null : p.find(path);
            if (entry == null) {
                headers(out, "404 Not Found", 0, "text/plain", null);
                return keep;
            }
            total = entry.size;
        }

        long from = 0, to = total - 1;
        boolean partial = false;
        if (range != null && range.startsWith("bytes=")) {
            String[] r = range.substring(6).split(",")[0].split("-", 2);
            try {
                if (r.length == 2 && !r[0].trim().isEmpty()) {
                    from = Long.parseLong(r[0].trim());
                    if (!r[1].trim().isEmpty()) to = Math.min(to, Long.parseLong(r[1].trim()));
                    partial = true;
                } else if (r.length == 2 && !r[1].trim().isEmpty()) {
                    from = Math.max(0, total - Long.parseLong(r[1].trim()));
                    partial = true;
                }
            } catch (NumberFormatException e) { from = 0; to = total - 1; partial = false; }
            if (partial && from > to) {
                headers(out, "416 Range Not Satisfiable", 0, "text/plain", "Content-Range: bytes */" + total + "\r\n");
                return keep;
            }
        }
        long length = to - from + 1;
        byte[] buffer = new byte[(int) Math.max(16, Math.min(length, 65536))];
        try (InputStream body = own != null ? new ByteArrayInputStream(own, (int) from, (int) length) : pack.open(entry, from, length)) {
            int n = length == 0 ? 0 : fill(body, buffer, length);
            String type = TYPES.get(path.substring(path.lastIndexOf('.') + 1).toLowerCase(Locale.ROOT));
            // the pictures are WebP under their old names (build_mobile.py)
            if (from == 0 && n > 12 && buffer[0] == 'R' && buffer[1] == 'I' && buffer[8] == 'W' && buffer[9] == 'E') type = "image/webp";
            headers(out, partial ? "206 Partial Content" : "200 OK", length, type == null ? "application/octet-stream" : type,
                partial ? "Content-Range: bytes " + from + "-" + to + "/" + total + "\r\n" : null);
            if (head) return keep;
            for (long left = length; left > 0; ) {
                if (n <= 0) throw new IOException("the file ends early");
                out.write(buffer, 0, n);
                left -= n;
                n = left > 0 ? fill(body, buffer, left) : 0;
            }
        }
        out.flush();
        return keep;
    }

    private static int fill(InputStream in, byte[] b, long left) throws IOException {
        int want = (int) Math.min(b.length, left), n = 0;
        while (n < want) {
            int k = in.read(b, n, want - n);
            if (k < 0) break;
            n += k;
        }
        return n;
    }

    private byte[] asset(String path) throws IOException {
        try (InputStream in = assets.open("www/" + path, AssetManager.ACCESS_STREAMING)) {
            ByteArrayOutputStream all = new ByteArrayOutputStream(Math.max(1024, in.available()));
            byte[] b = new byte[65536];
            for (int n; (n = in.read(b)) > 0; ) all.write(b, 0, n);
            return all.toByteArray();
        } catch (FileNotFoundException e) { return null; }
    }

    private static void headers(OutputStream out, String status, long length, String type, String extra) throws IOException {
        // no-store: the files are on the phone already, and WebView would keep a second copy
        out.write(("HTTP/1.1 " + status + "\r\nContent-Type: " + type + "\r\nContent-Length: " + length
            + "\r\nAccept-Ranges: bytes\r\nCache-Control: no-store\r\n" + (extra == null ? "" : extra) + "\r\n").getBytes(StandardCharsets.US_ASCII));
    }
}
