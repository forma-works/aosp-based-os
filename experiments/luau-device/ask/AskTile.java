package works.forma.ask;

import android.app.PendingIntent;
import android.content.Intent;
import android.service.quicksettings.TileService;

public final class AskTile extends TileService {
    @Override public void onClick() {
        super.onClick();
        if (isLocked()) unlockAndRun(this::launch);
        else launch();
    }

    private void launch() {
        Intent ask = new Intent(this, Ask.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        startActivityAndCollapse(PendingIntent.getActivity(this, 0, ask, PendingIntent.FLAG_IMMUTABLE));
    }
}
