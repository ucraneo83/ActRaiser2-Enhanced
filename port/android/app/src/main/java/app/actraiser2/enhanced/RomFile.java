package app.actraiser2.enhanced;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.Arrays;
import java.util.Enumeration;
import java.util.zip.CRC32;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;

/** Finds the player's ROM in the chosen file by its checksum: as it is, with the 512 bytes a copier puts in front, or
 *  inside a zip file, whatever it is called there. (The way Quintet Recomp's app does it.) Nothing of Android in here:
 *  tools/test_rom_file.sh runs it on a PC. */
final class RomFile {
    static final String NAME = "ActRaiser 2 (USA).sfc";       // as in port/rom_identity.txt
    static final long CRC = 0x4901F718L;
    private static final int SIZE = 1572864, HEADER = 512;

    private RomFile() {
    }

    /** The bare ROM, or null when it is not in there. */
    static byte[] find(File file) throws IOException {
        byte[] rom;
        try (InputStream in = new FileInputStream(file)) {
            rom = match(in);
        }
        if (rom != null || !isZip(file)) return rom;
        try (ZipFile zip = new ZipFile(file)) {
            for (Enumeration<? extends ZipEntry> all = zip.entries(); all.hasMoreElements(); ) {
                ZipEntry entry = all.nextElement();
                if (entry.isDirectory()) continue;
                try (InputStream in = zip.getInputStream(entry)) {
                    rom = match(in);
                } catch (IOException e) {
                    continue;                                 // damaged or locked: the ROM may be another entry
                }
                if (rom != null) return rom;
            }
        }
        return null;
    }

    private static boolean isZip(File file) throws IOException {
        try (InputStream in = new FileInputStream(file)) {
            return in.read() == 'P' && in.read() == 'K';
        }
    }

    /** Never keeps more than a ROM's size, however large the file is. */
    private static byte[] match(InputStream in) throws IOException {
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        byte[] block = new byte[65536];
        for (int n; (n = in.read(block)) > 0; ) {
            out.write(block, 0, n);
            if (out.size() > SIZE + HEADER) return null;
        }
        int skip = out.size() - SIZE;
        if (skip != 0 && skip != HEADER) return null;
        byte[] data = out.toByteArray();
        CRC32 crc = new CRC32();
        crc.update(data, skip, SIZE);
        return crc.getValue() == CRC ? Arrays.copyOfRange(data, skip, data.length) : null;
    }
}
