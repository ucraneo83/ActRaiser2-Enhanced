package app.actraiser2.enhanced;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.res.AssetManager;
import android.database.Cursor;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.OpenableColumns;
import android.system.ErrnoException;
import android.system.Os;
import android.util.Log;
import android.view.KeyEvent;
import android.view.InputDevice;
import android.view.View;
import android.view.ViewGroup;

import org.libsdl.app.SDLActivity;

import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;

/** SDL's activity, plus what the game needs on Android: its files, the file picker and the on-screen buttons. */
public class ActRaiser2Activity extends SDLActivity {
    private static final String TAG = "ActRaiser2";
    private static final String STATE = "background.state";   // also named in android_glue.c
    private static final int PICK = 0x4152;                   // request code of the file picker
    private static final int GIVE = 0x4153;                   // and of the place for an export
    private static final long LARGEST_FILE = 64L << 20;

    static native int nativeMode();
    static native void nativeButtons(int buttons);
    static native void nativeOpenMenu();
    static native void nativeMenu(int what);
    static native void nativeTouch(boolean shown);
    static native boolean nativeMenuShown();                  // MENU, which the player can hide
    static native void nativeMenuPeek();                      // shown again for a few seconds
    static native void nativeFast(boolean down);              // fast forward's button on the screen
    static native void nativePicked(String path, String name);          // "" as path: nothing was chosen

    private TouchPad touchPad;

    @Override
    protected String[] getLibraries() {
        return new String[] {"main"};                         // SDL is linked into it
    }

    /** Android closed the app while it was in the background: go on from there, without the start screen. */
    @Override
    protected String[] getArguments() {
        File kept = new File(getFilesDir(), STATE), state = new File(getFilesDir(), "resume.state");
        // Renamed first: a state that does not load must not keep the start screen away at every start.
        if (!kept.isFile() || !kept.renameTo(state)) return new String[0];
        return new String[] {"--no-launcher", "--resume-state", state.getAbsolutePath()};
    }

    @Override
    protected void onCreate(Bundle saved) {
        try {
            unpack();
        } catch (IOException | android.content.pm.PackageManager.NameNotFoundException e) {
            Log.e(TAG, "could not unpack the program's files", e);
        }
        // The start screen keeps the ROM here, where the builds before this one kept it.
        File rom = new File(getFilesDir(), "roms/ActRaiser 2 (USA).sfc");
        if (!rom.getParentFile().isDirectory() && !rom.getParentFile().mkdirs()) Log.e(TAG, "no folder for the ROM");
        try {
            Os.setenv("START_ROM", rom.getAbsolutePath(), true);
        } catch (ErrnoException e) {
            Log.e(TAG, "START_ROM", e);
        }
        super.onCreate(saved);
        if (mLayout != null) {
            touchPad = new TouchPad(this);
            mLayout.addView(touchPad, new ViewGroup.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        }
    }

    /** SDL 2.32's HIDDeviceManager registers its receivers without saying whether other apps may reach them. From
     *  Android 13 on that has to be said (an app made for Android 14 is closed for it): no, they may not. */
    @Override
    public Intent registerReceiver(BroadcastReceiver receiver, IntentFilter filter) {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU)
            return super.registerReceiver(receiver, filter, Context.RECEIVER_NOT_EXPORTED);
        return super.registerReceiver(receiver, filter);
    }

    @Override
    protected void onDestroy() {
        super.onDestroy();
        // The game's memory is made for one run per process: the next start must get a new one.
        System.exit(0);
    }

    @Override
    public void onWindowFocusChanged(boolean focus) {
        super.onWindowFocusChanged(focus);
        if (focus) hideBars();
        else if (touchPad != null) touchPad.release();
    }

    private void hideBars() {
        getWindow().getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY
                | View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                | View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
    }

    /** The phone's own Back opens the settings menu, and goes one step back in it. A controller's button does not. */
    @Override
    public boolean dispatchKeyEvent(KeyEvent event) {
        boolean pad = (event.getSource() & InputDevice.SOURCE_GAMEPAD) == InputDevice.SOURCE_GAMEPAD
                || (event.getSource() & InputDevice.SOURCE_JOYSTICK) == InputDevice.SOURCE_JOYSTICK;
        if (event.getKeyCode() == KeyEvent.KEYCODE_BACK && !pad && touchPad != null) {
            int mode = nativeMode();
            if (mode != 0) {
                if (event.getAction() == KeyEvent.ACTION_UP && !event.isCanceled()) {
                    if (mode == 2) nativeMenu(TouchPad.BACK);
                    else nativeOpenMenu();
                }
                return true;
            }
        }
        return super.dispatchKeyEvent(event);
    }

    // ── The program's own files: fonts, the accessibility package, licences ──

    private void unpack() throws IOException, android.content.pm.PackageManager.NameNotFoundException {
        String version = Long.toString(getPackageManager().getPackageInfo(getPackageName(), 0).lastUpdateTime);
        File stamp = new File(getFilesDir(), "unpacked.txt");
        if (stamp.isFile() && version.equals(
                new String(Files.readAllBytes(stamp.toPath()), StandardCharsets.UTF_8))) return;
        unpack(getAssets(), "content", getFilesDir());
        Files.write(stamp.toPath(), version.getBytes(StandardCharsets.UTF_8));
    }

    private static void unpack(AssetManager assets, String from, File to) throws IOException {
        String[] names = assets.list(from);
        if (names == null || names.length == 0) {
            try (InputStream in = assets.open(from)) {
                copy(in, to);
            }
            return;
        }
        if (!to.isDirectory() && !to.mkdirs()) throw new IOException("no folder " + to);
        for (String name : names) unpack(assets, from + "/" + name, new File(to, name));
    }

    private static void copy(InputStream in, File to) throws IOException {
        File part = new File(to.getPath() + ".part");
        long size = 0;
        try (OutputStream out = new FileOutputStream(part)) {
            byte[] block = new byte[65536];
            for (int n; (n = in.read(block)) > 0; ) {
                if ((size += n) > LARGEST_FILE) throw new IOException("file too large");
                out.write(block, 0, n);
            }
        } catch (IOException e) {
            part.delete();
            throw e;
        }
        if (!part.renameTo(to)) throw new IOException("could not write " + to);
    }

    // ── The file picker ──

    /** Called on the game's thread by android_glue.c. What is chosen is copied into the app's own folder; the start screen looks at it
     *  there, also inside a zip, and says whether it is the right one (start_screen.c). */
    @SuppressWarnings("unused")
    public void pick() {
        runOnUiThread(() -> {
            Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT);
            intent.addCategory(Intent.CATEGORY_OPENABLE);
            intent.setType("*/*");                            // Android knows no file type for SNES games
            try {
                startActivityForResult(intent, PICK);
            } catch (android.content.ActivityNotFoundException e) {
                nativePicked("", "NO FILE CHOOSER ON THIS DEVICE");
            }
        });
    }

    private File given;

    /** An export of the start screen, called on the game's thread: the player says where the zip goes (a folder, a cloud drive), then it is
     *  copied there. nativePicked: "" and "+" with its name when it is stored, "-" when called off, else what went wrong. (After Quintet Enhanced Recomp.) */
    @SuppressWarnings("unused")
    public void give(String file, String name) {
        runOnUiThread(() -> {
            given = new File(getFilesDir(), file);
            Intent intent = new Intent(Intent.ACTION_CREATE_DOCUMENT);
            intent.addCategory(Intent.CATEGORY_OPENABLE);
            intent.setType("application/zip");
            intent.putExtra(Intent.EXTRA_TITLE, name);
            try {
                startActivityForResult(intent, GIVE);
            } catch (android.content.ActivityNotFoundException e) {
                nativePicked("", "NO FILE CHOOSER ON THIS DEVICE");
            }
        });
    }

    private void store(Uri uri, File from) {
        try (InputStream in = new FileInputStream(from); OutputStream out = getContentResolver().openOutputStream(uri, "wt")) {
            if (out == null) throw new IOException("no file");
            byte[] block = new byte[65536];
            for (int n; (n = in.read(block)) > 0; ) out.write(block, 0, n);
            out.flush();
        } catch (IOException | RuntimeException e) {
            Log.e(TAG, "could not store the export", e);
            try {
                android.provider.DocumentsContract.deleteDocument(getContentResolver(), uri);
            } catch (Exception half) {
                Log.w(TAG, "half a file may be left there", half);
            }
            nativePicked("", "THE FILE COULD NOT BE WRITTEN");
            return;
        }
        nativePicked("", "+" + nameOf(uri));                  // the phone may have given it another name
    }

    @Override
    protected void onActivityResult(int request, int result, Intent data) {
        if (request == GIVE) {
            Uri to = result == Activity.RESULT_OK && data != null ? data.getData() : null;
            File from = given;
            if (to == null || from == null) nativePicked("", "-");
            else new Thread(() -> store(to, from)).start();
            return;
        }
        if (request != PICK) {
            super.onActivityResult(request, result, data);
            return;
        }
        Uri uri = result == Activity.RESULT_OK && data != null ? data.getData() : null;
        if (uri == null) nativePicked("", "");                // nothing chosen
        else new Thread(() -> fetch(uri)).start();
    }

    private void fetch(Uri uri) {
        File chosen = new File(getFilesDir(), "picked.tmp");
        try (InputStream in = getContentResolver().openInputStream(uri)) {
            if (in == null) throw new IOException("no file");
            copy(in, chosen);
            nativePicked(chosen.getAbsolutePath(), nameOf(uri));
        } catch (IOException | RuntimeException e) {
            Log.e(TAG, "could not take the chosen file", e);
            nativePicked("", "THE FILE COULD NOT BE READ");
        }
    }

    private String nameOf(Uri uri) {
        String[] want = {OpenableColumns.DISPLAY_NAME};
        try (Cursor c = getContentResolver().query(uri, want, null, null, null)) {
            if (c != null && c.moveToFirst() && c.getString(0) != null) return c.getString(0);
        } catch (RuntimeException e) {
            Log.w(TAG, "the file has no name", e);
        }
        return "?";
    }
}
