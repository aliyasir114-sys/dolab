import 'package:dolab_api/dolab_api.dart';
import 'package:material_ui/material_ui.dart';

import '../api/api_client.dart';
import '../services.dart';
import '../strings.dart';

/// Record that [item] is worn today, and say so at the bottom of the screen with an "Undo" that
/// takes back only what this press added. [onChanged] reads the device's copy again; it runs
/// after the wear and after an undo, and must itself check that its screen is still there.
Future<void> wearWithUndo(BuildContext context, Services services, ItemOut item,
    Future<void> Function() onChanged) async {
  final s = Strings.of(context);
  final messenger = ScaffoldMessenger.of(context);
  void say(String text, {SnackBarAction? action}) {
    messenger
      ..clearSnackBars()
      ..showSnackBar(SnackBar(
        key: const Key('wear-message'),
        content: Text(text),
        action: action,
        persist: false,
        duration: Duration(seconds: action == null ? 4 : 8),
      ));
  }

  String failed(ApiError error) => error.offline ? s.needsConnection : s.conflict;

  try {
    final worn = await services.writer.wear(item.id);
    final day = worn.lastWornAt;
    say('${item.name}: ${s.wornToday}',
        // The day may have been recorded already, on another device: then there is nothing to undo.
        action: worn.wearCount <= item.wearCount || day == null
            ? null
            : SnackBarAction(
                label: s.undoWear,
                onPressed: () async {
                  try {
                    await services.writer.undoWear(item.id, day);
                    say('${item.name}: ${s.wearUndone}');
                  } on ApiError catch (error) {
                    say(failed(error));
                  }
                  await onChanged();
                },
              ));
  } on ApiError catch (error) {
    say(error.status == 409 ? s.cannotWear : failed(error));
  }
  await onChanged();
}
