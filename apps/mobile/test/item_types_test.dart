import 'package:dolab_mobile/items/item_types.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  test('every type has a unique key and a short name in both languages', () {
    final keys = <String>{};
    for (final type in itemTypes) {
      expect(type.key, matches(RegExp(r'^[a-z]+$')));
      expect(keys.add(type.key), isTrue, reason: 'duplicate ${type.key}');
      for (final name in [type.ar, type.en]) {
        expect(name.trim(), isNotEmpty);
        expect(name.length, lessThanOrEqualTo(60));
      }
    }
  });

  test('names are unique in each language, and follow the screen language', () {
    for (final arabic in [true, false]) {
      final names = itemTypes.map((t) => typeName(t, arabic: arabic)).toList();
      expect(names.toSet().length, names.length);
    }
    final jalabiya = itemTypes.firstWhere((t) => t.key == 'jalabiya');
    expect(typeName(jalabiya, arabic: true), 'جلابية');
    expect(typeName(jalabiya, arabic: false), 'Jalabiya');
  });
}
