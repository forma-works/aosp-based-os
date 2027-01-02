package works.forma.ask;

import android.app.PendingIntent;
import android.content.Intent;
import android.os.SystemClock;
import android.service.quicksettings.TileService;
import java.util.UUID;

public final class AskTile extends TileService {
    private static final String FROM_TILE = "works.forma.ask.FROM_TILE";
    private static String invocation;
    private static long expires;

    // Both callbacks run on our main thread. An exported ACTION_SEND or launcher
    // activity must not be enough to request the lab's foreground-app lookup.
    static boolean consume(Intent intent) {
        if (!FROM_TILE.equals(intent.getAction()) || invocation == null
                || !invocation.equals(intent.getStringExtra("invocation"))) return false;
        invocation = null;
        return SystemClock.elapsedRealtime() < expires;
    }

    @Override public void onClick() {
        super.onClick();
        if (isLocked()) unlockAndRun(this::launch);
        else launch();
    }

    private void launch() {
        invocation = UUID.randomUUID().toString();
        expires = SystemClock.elapsedRealtime() + 10_000;
        Intent ask = new Intent(this, Ask.class).setAction(FROM_TILE)
                .putExtra("invocation", invocation).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        startActivityAndCollapse(PendingIntent.getActivity(this, 0, ask,
                PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_CANCEL_CURRENT | PendingIntent.FLAG_ONE_SHOT));
    }
}
