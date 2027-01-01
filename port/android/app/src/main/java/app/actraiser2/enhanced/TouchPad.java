package app.actraiser2.enhanced;

import android.annotation.SuppressLint;
import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.view.InputDevice;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.view.View;

import org.libsdl.app.SDLActivity;

/** SNES buttons on the screen, for playing without a controller. Hidden in the start screen. While one
 *  is connected only MENU stays, as in Quintet Enhanced Recomp: many small controllers have no handy way to open the settings.
 *  In the settings menu a touch beside the buttons goes on to the menu, whose lines can be tapped (after Quintet Recomp). */
@SuppressLint("ViewConstructor")
final class TouchPad extends View {
    private static final int B = PadLayout.B, START = PadLayout.START, UP = PadLayout.UP, DOWN = PadLayout.DOWN,
            LEFT = PadLayout.LEFT, RIGHT = PadLayout.RIGHT, A = PadLayout.A, MENU = PadLayout.MENU, FAST = PadLayout.FAST;
    static final int BACK = 8;                                // of nativeMenu()

    private final Paint fill = new Paint(Paint.ANTI_ALIAS_FLAG), line = new Paint(Paint.ANTI_ALIAS_FLAG),
            text = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Runnable watch = this::watch;
    private PadLayout place = new PadLayout(1, 1, false);
    private int held, spent, mode;
    private boolean wanted, small, hidden, tapping;           // small: only MENU; hidden: all but MENU, which the player has hidden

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
    protected void onSizeChanged(int w, int h, int oldW, int oldH) {
        super.onSizeChanged(w, h, oldW, oldH);
        release();                                            // turned while a button was held
        place = new PadLayout(Math.max(w, 1), Math.max(h, 1), mode == 2);
        invalidate();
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
        boolean show = now != 0, pad = show && controller();
        if (show) hide(!ActRaiser2Activity.nativeMenuShown());
        if (now != mode || show != wanted || pad != small) {
            release();
            mode = now;
            wanted = show;
            small = pad;
            ActRaiser2Activity.nativeTouch(!pad);              // the menu is drawn between the buttons only where they are
            place = new PadLayout(Math.max(getWidth(), 1), Math.max(getHeight(), 1), mode == 2);
            invalidate();
        }
        removeCallbacks(watch);
        postDelayed(watch, 250);
    }

    private void hide(boolean on) {
        if (on == hidden) return;
        hidden = on;
        invalidate();
    }

    private static boolean controller() {
        for (int id : InputDevice.getDeviceIds()) {
            InputDevice d = InputDevice.getDevice(id);
            if (d != null && !d.isVirtual()
                    && (d.getSources() & InputDevice.SOURCE_GAMEPAD) == InputDevice.SOURCE_GAMEPAD
                    && d.hasKeys(KeyEvent.KEYCODE_BUTTON_X)[0]) return true;      // not a fingerprint reader or a remote
        }
        return false;
    }

    /** Let go of everything. A finger still down counts again only once it has left its button: MENU held a little longer
     *  closed the menu and opened it again at once (up to build 11). */
    void release() {
        spent |= held;
        hold(0);
    }

    @SuppressLint("ClickableViewAccessibility")
    @Override
    public boolean onTouchEvent(MotionEvent e) {
        if (!wanted) return false;                            // the program gets the touch itself
        int action = e.getActionMasked(), now = 0;
        if (hidden && action == MotionEvent.ACTION_DOWN && (place.at(e.getX(), e.getY()) == MENU
                || Math.max(e.getX(), e.getY()) < .13f * Math.min(getWidth(), getHeight()))) {
            ActRaiser2Activity.nativeMenuPeek();              // this touch only shows it
            hide(false);
            spent = MENU;
            return true;
        }
        // Beside MENU the whole touch goes to the program, as without these buttons.
        if (small && action == MotionEvent.ACTION_DOWN && (place.at(e.getX(), e.getY()) & MENU) == 0) return false;
        boolean end = action == MotionEvent.ACTION_UP || action == MotionEvent.ACTION_CANCEL;
        if (action == MotionEvent.ACTION_DOWN) {
            tapping = mode == 2 && place.at(e.getX(), e.getY()) == 0 && Math.hypot(e.getX() - place.padX, e.getY() - place.padY) > place.padR;
            if (tapping) SDLActivity.onNativeMouse(MotionEvent.BUTTON_PRIMARY, MotionEvent.ACTION_DOWN, e.getX(), e.getY(), false);
        }
        if (tapping) {
            if (end) {
                SDLActivity.onNativeMouse(0, MotionEvent.ACTION_UP, e.getX(), e.getY(), false);
                tapping = false;
            }
            return true;
        }
        if (!end)
            for (int i = 0; i < e.getPointerCount(); i++)
                if (action != MotionEvent.ACTION_POINTER_UP || i != e.getActionIndex()) now |= place.at(e.getX(i), e.getY(i)) & (small ? MENU : -1);
        if (hidden) now &= ~MENU;
        spent = action == MotionEvent.ACTION_DOWN ? 0 : spent & now;
        hold(now & ~spent);
        return true;
    }

    private void hold(int now) {
        int pressed = now & ~held, changed = now ^ held;
        if (changed == 0) return;
        held = now;
        if ((changed & FAST) != 0) ActRaiser2Activity.nativeFast((now & FAST) != 0);
        if (mode == 2) {
            ActRaiser2Activity.nativeButtons(0);
            int[][] moves = {{UP, 0}, {DOWN, 1}, {LEFT, 2}, {RIGHT, 3}, {A, 4}, {B, 5}, {MENU, 6}, {START, 7}};
            for (int[] m : moves) if ((pressed & m[0]) != 0) ActRaiser2Activity.nativeMenu(m[1]);
        } else {
            ActRaiser2Activity.nativeButtons(now & 0xFFF);
            if ((pressed & MENU) != 0) ActRaiser2Activity.nativeOpenMenu();
        }
        invalidate();
    }

    @Override
    protected void onDraw(Canvas c) {
        if (!wanted) return;
        PadLayout p = place;
        line.setStrokeWidth(p.unit * .004f);
        if (!small) {
            disc(c, p.padX, p.padY, p.padR, false);
            int[] way = {RIGHT, DOWN, LEFT, UP};
            for (int i = 0; i < 4; i++)
                disc(c, p.padX + p.padR * .62f * (float) Math.cos(i * Math.PI / 2),
                        p.padY + p.padR * .62f * (float) Math.sin(i * Math.PI / 2), p.padR * .30f, (held & way[i]) != 0);
        }
        for (int i = 0; i < PadLayout.BITS.length; i++) {
            if (p.r[i] == 0 || small && PadLayout.BITS[i] != MENU || hidden && PadLayout.BITS[i] == MENU) continue;
            String name = PadLayout.NAMES[i];
            disc(c, p.x[i], p.y[i], p.r[i], (held & PadLayout.BITS[i]) != 0);
            text.setTextSize(p.r[i] * (name.length() > 1 ? .46f : .75f));
            c.drawText(name, p.x[i], p.y[i] - (text.ascent() + text.descent()) / 2, text);
        }
    }

    private void disc(Canvas c, float x, float y, float r, boolean on) {
        fill.setColor(on ? 0x70FFFFFF : 0x28FFFFFF);
        c.drawCircle(x, y, r, fill);
        c.drawCircle(x, y, r, line);
    }
}
