package app.stella.reloaded;

import java.io.ByteArrayOutputStream;
import java.io.EOFException;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import org.json.JSONArray;
import org.json.JSONObject;

/** Atomic immutable-resource staging; private appdata is never replaced. */
public final class ResourceInstaller {
    public interface ResourceSource { InputStream open(String name) throws IOException; }
    public interface Progress { void update(int value); }

    public static void prepare(ResourceSource source, File filesDirectory, Progress listener) throws Exception {
        JSONObject metadata;
        try (InputStream input = source.open("runtime/files.json")) {
            metadata = new JSONObject(readText(input));
        }
        File root = new File(filesDirectory, "stella");
        File marker = new File(root, "resources.version");
        String fingerprint = metadata.getString("fingerprint");
        if (marker.isFile() && new File(root, "data/scripts/game.lua").isFile()) {
            try (InputStream input = new FileInputStream(marker)) {
                if (fingerprint.equals(readText(input))) return;
            }
        }
        if (!root.isDirectory() && !root.mkdirs()) throw new IOException("Cannot create game directory");
        File staging = new File(root, "resource-staging");
        deleteTree(staging);
        if (!staging.mkdirs()) throw new IOException("Cannot create staging directory");
        JSONArray entries = metadata.getJSONArray("files");
        long cursor = 0;
        byte[] buffer = new byte[65536];
        try (InputStream packed = source.open("runtime/data.pack")) {
            for (int index = 0; index < entries.length(); index++) {
                JSONObject entry = entries.getJSONObject(index);
                String path = entry.getString("path");
                if (!(path.startsWith("data/") || path.startsWith("host-fonts/"))) {
                    throw new IOException("Unexpected resource directory");
                }
                File target = new File(staging, path);
                if (!target.getCanonicalPath().startsWith(staging.getCanonicalPath() + File.separator)) {
                    throw new IOException("Unexpected resource path");
                }
                long start = entry.getLong("start"), end = entry.getLong("end");
                if (start != cursor || end < start || end - start > 67108864L) {
                    throw new IOException("Invalid resource bounds");
                }
                File parent = target.getParentFile();
                if (!parent.isDirectory() && !parent.mkdirs()) throw new IOException("Cannot create resource directory");
                try (FileOutputStream output = new FileOutputStream(target)) {
                    long remaining = end - start;
                    while (remaining > 0) {
                        int count = packed.read(buffer, 0, (int)Math.min(buffer.length, remaining));
                        if (count < 0) throw new EOFException("Incomplete game data");
                        if (count == 0) continue;
                        output.write(buffer, 0, count);
                        remaining -= count;
                    }
                }
                cursor = end;
                if (index % 32 == 0 || index == entries.length() - 1) {
                    final int value = (int)(100L * cursor / metadata.getLong("size"));
                    listener.update(value);
                }
            }
            if (cursor != metadata.getLong("size") || packed.read() != -1) {
                throw new IOException("Game data size mismatch");
            }
        }
        // Only immutable resource directories are replaced. Save data lives
        // separately in root/appdata and is preserved across engine updates.
        for (String directory : new String[] { "data", "host-fonts" }) {
            File current = new File(root, directory);
            deleteTree(current);
            if (!new File(staging, directory).renameTo(current)) throw new IOException("Cannot install game resources");
        }
        deleteTree(staging);
        File temporaryMarker = new File(root, "resources.version.tmp");
        try (FileOutputStream output = new FileOutputStream(temporaryMarker)) {
            output.write(fingerprint.getBytes(StandardCharsets.UTF_8));
            output.getFD().sync();
        }
        if (!temporaryMarker.renameTo(marker)) throw new IOException("Cannot commit resource version");
    }

    private static String readText(InputStream input) throws IOException {
        ByteArrayOutputStream output = new ByteArrayOutputStream();
        byte[] buffer = new byte[8192];
        int count;
        while ((count = input.read(buffer)) != -1) output.write(buffer, 0, count);
        return new String(output.toByteArray(), StandardCharsets.UTF_8);
    }

    private static void deleteTree(File file) throws IOException {
        if (!file.exists()) return;
        if (file.isDirectory()) {
            File[] children = file.listFiles();
            if (children == null) throw new IOException("Cannot list resource directory");
            for (File child : children) deleteTree(child);
        }
        if (!file.delete()) throw new IOException("Cannot replace resource file");
    }
}
