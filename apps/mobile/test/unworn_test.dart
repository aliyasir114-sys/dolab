import 'package:dolab_api/dolab_api.dart';
import 'package:dolab_mobile/items/unworn.dart';
import 'package:dolab_mobile/strings.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:material_ui/material_ui.dart';

import 'fake_server.dart';

ItemOut item({String status = 'available', String added = '2026-10-01T10:00:00Z', String? worn}) =>
    ItemOut.fromJson(itemJson('a', 'Shirt', status: status, added: added, worn: worn));

void main() {
  final now = DateTime(2026, 12, 15, 12);

  test('an available item not worn for the period or more is unworn', () {
    expect(isUnworn(item(worn: '2026-10-16'), 60, now), isTrue); // exactly 60 days
    expect(isUnworn(item(worn: '2026-10-17'), 60, now), isFalse);
    expect(isUnworn(item(worn: '2026-12-14'), 14, now), isFalse);
  });

  test('a never-worn item counts from the day it was added', () {
    expect(isUnworn(item(added: '2026-10-01T10:00:00Z'), 60, now), isTrue);
    expect(isUnworn(item(added: '2026-12-01T10:00:00Z'), 60, now), isFalse);
    expect(isUnworn(item(added: '2026-12-01T10:00:00Z'), 14, now), isTrue);
  });

  test('only available items count, and 0 turns the list off', () {
    expect(isUnworn(item(status: 'laundry'), 14, now), isFalse);
    expect(isUnworn(item(), 0, now), isFalse);
  });

  test('the period comes from the synced settings, 60 before the first sync', () {
    expect(unwornDays(null), 60);
    expect(unwornDays(SettingsOut.fromJson({'locale': 'ar', 'timezone': 'UTC', 'version': '0.1', 'unworn_days': 30})), 30);
  });

  test('a period set elsewhere is kept among the choices, in order', () {
    expect(unwornChoicesWith(60), unwornChoices);
    expect(unwornChoicesWith(45), [0, 14, 30, 45, 60, 90, 180, 365]);
  });

  test('periods read with the Arabic number forms', () {
    final ar = Strings.forLocale(const Locale('ar'));
    expect(ar.daysCount(0), 'أوقف التنبيه');
    expect(ar.daysCount(1), 'يوم واحد');
    expect(ar.daysCount(2), 'يومان');
    expect(ar.daysCount(3), '3 أيام');
    expect(ar.daysCount(14), '14 يوماً');
    expect(ar.daysCount(60), '60 يوماً');
    expect(ar.daysCount(180), '180 يوماً');
    expect(ar.daysCount(100), '100 يوم');
    expect(Strings.forLocale(const Locale('en')).daysCount(1), '1 day');
  });
}
