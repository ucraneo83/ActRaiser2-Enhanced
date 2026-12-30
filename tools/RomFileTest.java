package app.actraiser2.enhanced;

import java.io.File;
import java.util.Arrays;

/** For tools/test_rom_file.sh: RomFileTest ROM (yes|no FILE)... */
final class RomFileTest {
    public static void main(String[] a) throws Exception {
        byte[] rom = java.nio.file.Files.readAllBytes(new File(a[0]).toPath());
        int bad = 0;
        for (int i = 1; i < a.length; i += 2) {
            String got;
            try {
                byte[] r = RomFile.find(new File(a[i + 1]));
                got = r == null ? "no" : Arrays.equals(r, rom) ? "yes" : "another file";
            } catch (java.io.IOException e) {
                got = "no";                                   // the app shows the same message for both
            }
            if (!got.equals(a[i])) bad++;
            System.out.println((got.equals(a[i]) ? "ok     " : "FAULT  ") + new File(a[i + 1]).getName() + ": " + got);
        }
        System.exit(bad == 0 ? 0 : 1);
    }
}
