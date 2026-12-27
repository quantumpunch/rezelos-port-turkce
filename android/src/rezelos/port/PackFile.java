package rezelos.port;

import android.os.ParcelFileDescriptor;

import java.io.Closeable;
import java.io.EOFException;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.ByteOrder;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.zip.Inflater;
import java.util.zip.InflaterInputStream;

/**
 * The media (rezelos-veri.dat, viewer/tools/build_mobile.py): a plain zip read where it lies, any part of any entry. The one-file
 * app has the same entries in its own apk, a zip too, under WITHIN (derle.py).
 */
final class PackFile implements Closeable {
    static final String WITHIN = "veri/";

    static final class Entry {
        long size, packed, header;
        boolean stored;
        private long data = -1;
    }

    private final ParcelFileDescriptor fd;
    private final FileChannel file;
    private final HashMap<String, Entry> entries = new HashMap<>(100000);
    private final String prefix;

    PackFile(ParcelFileDescriptor fd, String prefix) throws IOException {
        this.fd = fd;
        this.prefix = prefix;
        file = new FileInputStream(fd.getFileDescriptor()).getChannel();
        try {
            readDirectory();
            if (!entries.containsKey("rezelos.json")) throw new IOException("not the game's file");
        } catch (IOException | RuntimeException e) {
            close();
            throw e instanceof IOException ? (IOException) e : new IOException(e);
        }
    }

    Entry find(String name) { return entries.get(name); }

    private ByteBuffer read(long at, int n) throws IOException {
        ByteBuffer b = ByteBuffer.allocate(n).order(ByteOrder.LITTLE_ENDIAN);
        while (b.hasRemaining()) if (file.read(b, at + b.position()) < 0) throw new EOFException();
        b.flip();
        return b;
    }

    private void readDirectory() throws IOException {
        long length = file.size();
        if (length < 22) throw new EOFException();
        int tail = (int) Math.min(length, 22 + 65535);
        ByteBuffer b = read(length - tail, tail);
        int end = tail - 22;
        while (end >= 0 && b.getInt(end) != 0x06054b50) end--;
        if (end < 0) throw new IOException("no zip directory: the file was copied only in part");
        int count = b.getShort(end + 10) & 0xffff;
        long size = b.getInt(end + 12) & 0xffffffffL, start = b.getInt(end + 16) & 0xffffffffL;
        if (size > 64 << 20 || start + size > length) throw new IOException("a damaged zip directory");
        ByteBuffer d = read(start, (int) size);
        byte[] raw = d.array();
        for (int i = 0, p = 0; i < count; i++) {
            if (d.getInt(p) != 0x02014b50) throw new IOException("a damaged zip directory");
            Entry e = new Entry();
            int method = d.getShort(p + 10) & 0xffff;
            if (method != 0 && method != 8) throw new IOException("an unknown compression");
            e.stored = method == 0;
            e.packed = d.getInt(p + 20) & 0xffffffffL;
            e.size = d.getInt(p + 24) & 0xffffffffL;
            e.header = d.getInt(p + 42) & 0xffffffffL;
            int name = d.getShort(p + 28) & 0xffff, extra = d.getShort(p + 30) & 0xffff, note = d.getShort(p + 32) & 0xffff;
            String path = new String(raw, p + 46, name, StandardCharsets.UTF_8);
            if (path.startsWith(prefix)) entries.put(path.substring(prefix.length()), e);
            p += 46 + name + extra + note;
        }
    }

    /** An entry's bytes from `from` on; only a stored one starts anywhere but at 0. */
    InputStream open(Entry e, long from, long length) throws IOException {
        if (e.data < 0) {
            ByteBuffer h = read(e.header, 30);
            if (h.getInt(0) != 0x04034b50) throw new IOException("a damaged entry");
            e.data = e.header + 30 + (h.getShort(26) & 0xffff) + (h.getShort(28) & 0xffff);
        }
        if (e.stored) return new Part(e.data + from, length);
        final Inflater inflater = new Inflater(true);
        InputStream in = new InflaterInputStream(new Part(e.data, e.packed), inflater, 32768) {
            @Override public void close() throws IOException { super.close(); inflater.end(); }
        };
        for (long left = from; left > 0; ) {
            long n = in.skip(left);
            if (n <= 0) throw new EOFException();
            left -= n;
        }
        return in;
    }

    @Override public void close() {
        try { file.close(); } catch (IOException ignored) { }
        try { fd.close(); } catch (IOException ignored) { }
    }

    /** A stretch of the file; positional reads, so many threads read side by side. */
    private final class Part extends InputStream {
        private long at, left;

        Part(long at, long length) { this.at = at; left = length; }

        @Override public int read() throws IOException {
            byte[] one = new byte[1];
            return read(one, 0, 1) < 0 ? -1 : one[0] & 0xff;
        }

        @Override public int read(byte[] b, int off, int len) throws IOException {
            if (left <= 0) return -1;
            int n = file.read(ByteBuffer.wrap(b, off, (int) Math.min(len, left)), at);
            if (n < 0) return -1;
            at += n;
            left -= n;
            return n;
        }

        @Override public int available() { return (int) Math.min(left, Integer.MAX_VALUE); }
    }
}
