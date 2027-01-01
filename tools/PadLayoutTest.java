package app.actraiser2.enhanced;

import java.awt.*;
import java.awt.image.BufferedImage;
import java.io.File;
import javax.imageio.ImageIO;

/** tools/test_pad_layout.sh: on many screens every button must be on the screen, clear of the others and of the picture;
 *  a finger on it must press it and nothing else. */
public class PadLayoutTest {
    static int bad;

    static void no(int w, int h, String what) {
        if (bad++ < 20) System.out.println("BAD " + w + " x " + h + ": " + what);
    }

    /** Sideways, where the space beside the picture is wide enough, nothing lies on the picture. */
    static void beside(PadLayout p, int w, int h) {
        float side = (w - h / PadLayout.SHAPE) / 2f;
        if (p.upright || side < .411f * h) return;
        for (int i = 0; i < PadLayout.BITS.length; i++)
            if (p.r[i] > 0 && p.x[i] + p.r[i] > side && p.x[i] - p.r[i] < w - side) no(w, h, PadLayout.NAMES[i] + " covers the picture");
        if (p.padX + p.padR > side) no(w, h, "the cross covers the picture");
    }

    static void check(int w, int h, float dp) {
        PadLayout p = new PadLayout(w, h, false);
        int n = PadLayout.BITS.length;
        float under = p.upright ? PadLayout.strip(w, h) + PadLayout.SHAPE * w : 0;
        if (p.y[8] - p.r[8] < 0 || p.y[8] + p.r[8] > (p.upright ? PadLayout.strip(w, h) : .25f * h) || p.x[8] > .25f * w) no(w, h, "MENU is not at the top left, clear of the picture");
        for (int i = 0; i < n; i++) {
            String a = PadLayout.NAMES[i];
            if (p.x[i] - p.r[i] < 0 || p.x[i] + p.r[i] > w || p.y[i] - p.r[i] < 0 || p.y[i] + p.r[i] > h) no(w, h, a + " is not wholly on the screen");
            if (i != 8 && h - under > .2f * h && p.y[i] - p.r[i] < under) no(w, h, a + " covers the picture");
            if (p.at(p.x[i], p.y[i]) != PadLayout.BITS[i]) no(w, h, a + " pressed gives " + p.at(p.x[i], p.y[i]));
            if (Math.hypot(p.x[i] - p.padX, p.y[i] - p.padY) < p.r[i] + p.padR) no(w, h, a + " lies on the cross");
            for (int j = i + 1; j < n; j++)
                if (Math.hypot(p.x[i] - p.x[j], p.y[i] - p.y[j]) < p.r[i] + p.r[j]) no(w, h, a + " lies on " + PadLayout.NAMES[j]);
        }
        if (p.padX - p.padR < 0 || p.padY + p.padR > h || h - under > .2f * h && p.padY - p.padR < under) no(w, h, "the cross is not in its place");
        if (p.y[6] != p.y[4] || p.y[7] != p.y[5] || p.x[6] <= p.x[4] || p.x[7] >= p.x[5]) no(w, h, "SELECT and START are not beside L and R, level with them");
        beside(p, w, h);
        if (p.unit >= 400 * dp) for (int i = 0; i < n; i++)      // a finger: 48 dp, "about"
            if (p.r[i] < 23 * dp) no(w, h, PadLayout.NAMES[i] + " is only " + Math.round(2 * p.r[i] / dp) + " dp");
        int[] dx = {1, 0, -1, 0}, dy = {0, 1, 0, -1}, want = {PadLayout.RIGHT, PadLayout.DOWN, PadLayout.LEFT, PadLayout.UP};
        for (int i = 0; i < 4; i++)
            if (p.at(p.padX + dx[i] * p.padR * .8f, p.padY + dy[i] * p.padR * .8f) != want[i]) no(w, h, "direction " + i);
    }

    /** With the settings menu open the cross, A, B and MENU stay where they are in the game, and the others are gone. */
    static void menu(int w, int h) {
        PadLayout p = new PadLayout(w, h, true), g = new PadLayout(w, h, false);
        int there = 0;
        for (int i = 0; i < PadLayout.BITS.length; i++) {
            if (p.r[i] == 0) continue;
            there |= PadLayout.BITS[i];
            if (p.x[i] != g.x[i] || p.y[i] != g.y[i] || p.r[i] != g.r[i]) no(w, h, PadLayout.NAMES[i] + " moves when the menu opens");
            if (p.at(p.x[i], p.y[i]) != PadLayout.BITS[i]) no(w, h, PadLayout.NAMES[i] + " (menu) pressed gives " + p.at(p.x[i], p.y[i]));
        }
        if (there != (PadLayout.A | PadLayout.B | PadLayout.MENU)) no(w, h, "menu buttons " + there);
        if (p.padX != g.padX || p.padY != g.padY || p.padR != g.padR) no(w, h, "the cross moves when the menu opens");
    }

    static void draw(int w, int h, String file) throws Exception {
        PadLayout p = new PadLayout(w, h, false);
        BufferedImage m = new BufferedImage(w, h, BufferedImage.TYPE_INT_RGB);
        Graphics2D g = m.createGraphics();
        g.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
        g.setColor(new Color(40, 70, 60));
        if (p.upright) g.fillRect(0, (int) PadLayout.strip(w, h), w, (int) (PadLayout.SHAPE * w));
        else {
            int pw = Math.min(w, (int) (h / PadLayout.SHAPE)), ph = (int) (pw * PadLayout.SHAPE);
            g.fillRect((w - pw) / 2, (h - ph) / 2, pw, ph);
        }
        disc(g, p.padX, p.padY, p.padR, "");
        for (int i = 0; i < 4; i++) disc(g, p.padX + p.padR * .62f * (float) Math.cos(i * Math.PI / 2), p.padY + p.padR * .62f * (float) Math.sin(i * Math.PI / 2), p.padR * .3f, "");
        for (int i = 0; i < PadLayout.BITS.length; i++) disc(g, p.x[i], p.y[i], p.r[i], PadLayout.NAMES[i]);
        ImageIO.write(m, "png", new File(file));
    }

    static void disc(Graphics2D g, float x, float y, float r, String name) {
        g.setColor(new Color(255, 255, 255, 50));
        g.fillOval((int) (x - r), (int) (y - r), (int) (2 * r), (int) (2 * r));
        g.setColor(new Color(255, 255, 255, 170));
        g.setStroke(new BasicStroke(3));
        g.drawOval((int) (x - r), (int) (y - r), (int) (2 * r), (int) (2 * r));
        g.setFont(new Font(Font.SANS_SERIF, Font.PLAIN, (int) (r * (name.length() > 1 ? .46 : .75))));
        FontMetrics f = g.getFontMetrics();
        g.drawString(name, x - f.stringWidth(name) / 2f, y + (f.getAscent() - f.getDescent()) / 2f);
    }

    public static void main(String[] a) throws Exception {
        float[][] real = {{1080, 2340, 2.625f}, {1080, 2400, 2.625f}, {1440, 3200, 3.5f}, {720, 1600, 1.75f}, {1080, 1920, 2.625f}, {1600, 2560, 2f},
                {1536, 2048, 2f}, {1812, 2176, 2.625f}, {1768, 2208, 2.625f}, {904, 2316, 2.625f}};          // width, height, dots per dp
        int n = 0;
        for (float[] s : real) for (int t = 0; t < 2; t++) { check((int) s[t], (int) s[1 - t], s[2]); menu((int) s[t], (int) s[1 - t]); n++; }
        for (int w = 500; w <= 2600; w += 50) for (int h = 500; h <= 2600; h += 50) { check(w, h, Math.min(w, h) / 411f); menu(w, h); n++; }
        for (int i = 0; i + 1 < a.length; i += 2) {
            String[] s = a[i].split("x");
            draw(Integer.parseInt(s[0]), Integer.parseInt(s[1]), a[i + 1]);
        }
        System.out.println(n + " screens, " + (bad == 0 ? "every button in its place" : bad + " BAD"));
        System.exit(bad == 0 ? 0 : 1);
    }
}
