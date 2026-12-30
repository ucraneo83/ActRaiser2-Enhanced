package app.actraiser2.enhanced;

import android.annotation.SuppressLint;
import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.view.InputDevice;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.view.View;

/** SNES buttons on the screen, for playing without a controller. Hidden in the launcher and while one is connected. */
@SuppressLint("ViewConstructor")
final class TouchPad extends View {
    // The host's order of the buttons.
    private static final int B = 1, Y = 2, SELECT = 4, START = 8, UP = 16, DOWN = 32, LEFT = 64, RIGHT = 128,
            A = 256, X = 512, L = 1024, R = 2048, MENU = 4096;

    /** Place in units of the screen's height: x from the left edge, or from the right edge when negative. */
    private static final class Button {
        final int bit;
        final String name;
        final float x, y, r;

        Button(int bit, String name, double x, double y, double r) {
            this.bit = bit;
            this.name = name;
            this.x = (float) x;
            this.y = (float) y;
            this.r = (float) r;
        }
    }

    private static final Button[] BUTTONS = {
            new Button(B, "B", -.29, .84, .085), new Button(A, "A", -.12, .67, .085),
            new Button(Y, "Y", -.46, .67, .085), new Button(X, "X", -.29, .50, .085),
            new Button(L, "L", .16, .20, .075), new Button(R, "R", -.16, .20, .075),
            new Button(SELECT, "SELECT", .62, .93, .055), new Button(START, "START", -.62, .93, .055),
            new Button(MENU, "MENU", .10, .06, .050),
    };
    private static final float PAD_X = .27f, PAD_Y = .67f, PAD_R = .21f;

    private final Paint fill = new Paint(Paint.ANTI_ALIAS_FLAG), line = new Paint(Paint.ANTI_ALIAS_FLAG),
            text = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Runnable watch = this::watch;
    private int held, mode;
    private boolean wanted;

    TouchPad(Context context) {
        super(context);
        line.setStyle(Paint.Style.STROKE);
        line.setColor(0x90FFFFFF);
        text.setColor(0xC0FFFFFF);
        text.setTextAlign(Paint.Align.CENTER);
        setWillNotDraw(false);
        setFocusable(false);
    }

    @Override
    protected void onAttachedToWindow() {
        super.onAttachedToWindow();
        watch();
    }

    @Override
    protected void onDetachedFromWindow() {
        removeCallbacks(watch);
        super.onDetachedFromWindow();
    }

    /** Four times a second: where the program is, and whether a controller is there. */
    private void watch() {
        int now = ActRaiser2Activity.nativeMode();
        boolean show = now != 0 && !controller();
        if (now != mode || show != wanted) {
            release();
            mode = now;
            wanted = show;
            invalidate();
        }
        removeCallbacks(watch);
        postDelayed(watch, 250);
    }

    private static boolean controller() {
        for (int id : InputDevice.getDeviceIds()) {
            InputDevice d = InputDevice.getDevice(id);
            if (d != null && !d.isVirtual()
                    && (d.getSources() & InputDevice.SOURCE_GAMEPAD) == InputDevice.SOURCE_GAMEPAD
                    && d.hasKeys(KeyEvent.KEYCODE_BUTTON_A)[0]) return true;
        }
        return false;
    }

    void release() {
        hold(0);
    }

    private float x(Button b) {
        return b.x < 0 ? getWidth() + b.x * getHeight() : b.x * getHeight();
    }

    @SuppressLint("ClickableViewAccessibility")
    @Override
    public boolean onTouchEvent(MotionEvent e) {
        if (!wanted) return false;                            // the launcher gets the touch
        int action = e.getActionMasked(), now = 0;
        if (action != MotionEvent.ACTION_UP && action != MotionEvent.ACTION_CANCEL)
            for (int i = 0; i < e.getPointerCount(); i++)
                if (action != MotionEvent.ACTION_POINTER_UP || i != e.getActionIndex()) now |= at(e.getX(i), e.getY(i));
        hold(now);
        return true;
    }

    private int at(float px, float py) {
        float h = getHeight(), dx = px / h - PAD_X, dy = py / h - PAD_Y, far = (float) Math.hypot(dx, dy);
        if (far < PAD_R * 1.35f) {
            if (far < PAD_R * .22f) return 0;
            int eighth = (int) Math.round(Math.atan2(dy, dx) / (Math.PI / 4)) & 7;     // 0 = right, then clockwise
            return new int[] {RIGHT, RIGHT | DOWN, DOWN, DOWN | LEFT, LEFT, LEFT | UP, UP, UP | RIGHT}[eighth];
        }
        int hit = 0;
        for (Button b : BUTTONS)
            if (Math.hypot(px - x(b), py - b.y * h) < b.r * h * 1.2f) hit |= b.bit;
        return hit;
    }

    private void hold(int now) {
        int pressed = now & ~held;
        if (now == held) return;
        held = now;
        if (mode == 2) {
            // The settings menu listens to the keyboard: arrows, Enter, Backspace, Insert.
            ActRaiser2Activity.nativeButtons(0);
            if ((pressed & UP) != 0) ActRaiser2Activity.tapKey(KeyEvent.KEYCODE_DPAD_UP);
            if ((pressed & DOWN) != 0) ActRaiser2Activity.tapKey(KeyEvent.KEYCODE_DPAD_DOWN);
            if ((pressed & LEFT) != 0) ActRaiser2Activity.tapKey(KeyEvent.KEYCODE_DPAD_LEFT);
            if ((pressed & RIGHT) != 0) ActRaiser2Activity.tapKey(KeyEvent.KEYCODE_DPAD_RIGHT);
            if ((pressed & (B | START)) != 0) ActRaiser2Activity.tapKey(KeyEvent.KEYCODE_ENTER);
            if ((pressed & A) != 0) ActRaiser2Activity.tapKey(KeyEvent.KEYCODE_DEL);
            if ((pressed & MENU) != 0) ActRaiser2Activity.tapKey(KeyEvent.KEYCODE_INSERT);
        } else {
            ActRaiser2Activity.nativeButtons(now & 0xFFF);
            if ((pressed & MENU) != 0) ActRaiser2Activity.nativeOpenMenu();
        }
        invalidate();
    }

    @Override
    protected void onDraw(Canvas c) {
        if (!wanted) return;
        float h = getHeight();
        line.setStrokeWidth(h * .004f);
        disc(c, PAD_X * h, PAD_Y * h, PAD_R * h, false);
        int[] way = {RIGHT, DOWN, LEFT, UP};
        for (int i = 0; i < 4; i++)
            disc(c, (PAD_X + PAD_R * .62f * (float) Math.cos(i * Math.PI / 2)) * h,
                    (PAD_Y + PAD_R * .62f * (float) Math.sin(i * Math.PI / 2)) * h, PAD_R * .30f * h,
                    (held & way[i]) != 0);
        for (Button b : BUTTONS) {
            float x = x(b), y = b.y * h;
            disc(c, x, y, b.r * h, (held & b.bit) != 0);
            text.setTextSize(h * (b.name.length() > 1 ? .024f : .060f));
            c.drawText(b.name, x, y - (text.ascent() + text.descent()) / 2, text);
        }
    }

    private void disc(Canvas c, float x, float y, float r, boolean on) {
        fill.setColor(on ? 0x70FFFFFF : 0x28FFFFFF);
        c.drawCircle(x, y, r, fill);
        c.drawCircle(x, y, r, line);
    }
}
