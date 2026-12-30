package app.actraiser2.enhanced;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.res.AssetManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.util.Log;
import android.view.KeyEvent;
import android.view.InputDevice;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Toast;

import org.libsdl.app.SDLActivity;

import java.io.ByteArrayInputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.concurrent.SynchronousQueue;

/** SDL's activity, plus what the game needs on Android: its files, the file picker and the on-screen buttons. */
public class ActRaiser2Activity extends SDLActivity {
    private static final String TAG = "ActRaiser2";
    private static final String STATE = "background.state";   // also named in android_glue.c
    private static final int PICK = 0x4152;                   // request code of the file picker
    private static final long LARGEST_FILE = 64L << 20;

    static native int nativeMode();
    static native void nativeButtons(int buttons);
    static native void nativeOpenMenu();
    static native void nativeMenu(int what);

    private final SynchronousQueue<String> picked = new SynchronousQueue<>();
    private TouchPad touchPad;

    @Override
    protected String[] getLibraries() {
        return new String[] {"SDL2", "main"};
    }

    /** Android closed the app while it was in the background: go on from there, without the launcher. */
    @Override
    protected String[] getArguments() {
        File kept = new File(getFilesDir(), STATE), state = new File(getFilesDir(), "resume.state");
        // Renamed first: a state that does not load must not keep the launcher away at every start.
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

    // ── The program's own files: launcher pictures, fonts, the accessibility package, licences ──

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

    /** Called on the game's thread by android_glue.c. Waits for the player; null when nothing was chosen. */
    @SuppressWarnings("unused")
    public String pickFile(String title) throws InterruptedException {
        runOnUiThread(() -> {
            Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT);
            intent.addCategory(Intent.CATEGORY_OPENABLE);
            intent.setType("*/*");                            // Android knows no file type for SNES games
            try {
                startActivityForResult(intent, PICK);
            } catch (android.content.ActivityNotFoundException e) {
                answer("");
            }
        });
        String path = picked.take();
        return path.isEmpty() ? null : path;
    }

    @Override
    protected void onActivityResult(int request, int result, Intent data) {
        if (request != PICK) {
            super.onActivityResult(request, result, data);
            return;
        }
        Uri uri = result == Activity.RESULT_OK && data != null ? data.getData() : null;
        new Thread(() -> answer(uri == null ? "" : fetch(uri))).start();
    }

    private void answer(String path) {
        new Thread(() -> {
            try {
                picked.put(path);
            } catch (InterruptedException ignored) {
            }
        }).start();
    }

    /** The path of the ROM in the app's own folder, or "" when it is not in the chosen file. */
    private String fetch(Uri uri) {
        File folder = new File(getFilesDir(), "roms"), chosen = new File(getCacheDir(), "chosen"), to = new File(folder, RomFile.NAME);
        try (InputStream in = getContentResolver().openInputStream(uri)) {
            if (in == null || (!folder.isDirectory() && !folder.mkdirs())) throw new IOException("no file or no folder");
            copy(in, chosen);
            byte[] rom = RomFile.find(chosen);
            if (rom == null) {
                tell("This is not ActRaiser 2 (USA).\nThe file, or one inside the zip, must have the CRC32 "
                        + String.format("%08X", RomFile.CRC) + ".");
                return "";
            }
            copy(new ByteArrayInputStream(rom), to);
            return to.getAbsolutePath();
        } catch (IOException | RuntimeException e) {
            Log.e(TAG, "could not take the chosen file", e);
            tell("The chosen file could not be read.");
            return "";
        } finally {
            chosen.delete();
        }
    }

    private void tell(String text) {
        runOnUiThread(() -> Toast.makeText(this, text, Toast.LENGTH_LONG).show());
    }
}
