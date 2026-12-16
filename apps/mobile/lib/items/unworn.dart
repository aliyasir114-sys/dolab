import 'package:dolab_api/dolab_api.dart';

/// Unworn items (PRD W10; phase 2, part 2f): the same rule as the server's
/// (services/api/app/unworn.py). An available item is unworn when the last day it was worn or,
/// if it was never worn, the day it was added to DOLAB is `days` or more before today. "Today"
/// and the day an item was added are read in the phone's time zone, which is the account's for
/// most people; around midnight the phone and the website can differ by a day.
const unwornDefaultDays = 60;

/// The periods the settings offer, in days; 0 turns the list off.
const unwornChoices = [0, 14, 30, 60, 90, 180, 365];

/// The account's period: the synced setting, or the default before the first sync.
int unwornDays(SettingsOut? settings) => settings?.unwornDays ?? unwornDefaultDays;

/// The choices to show: the usual ones, and the saved value if another device set one not among them.
List<int> unwornChoicesWith(int current) =>
    unwornChoices.contains(current) ? unwornChoices : ([...unwornChoices, current]..sort());

DateTime _day(DateTime t) => DateTime(t.year, t.month, t.day);

/// The day the item's time without wearing is counted from.
DateTime unwornSince(ItemOut item) {
  final worn = item.lastWornAt;
  if (worn != null) {
    final parsed = DateTime.tryParse(worn);
    if (parsed != null) return DateTime(parsed.year, parsed.month, parsed.day);
  }
  return _day(item.addedAt.toLocal());
}

bool isUnworn(ItemOut item, int days, DateTime now) {
  if (days <= 0 || item.status != 'available') return false;
  final today = _day(now);
  final limit = DateTime(today.year, today.month, today.day - days);
  return !unwornSince(item).isAfter(limit);
}
