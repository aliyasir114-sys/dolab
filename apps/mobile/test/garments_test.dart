import 'dart:io';

import 'package:dolab_api/dolab_api.dart';
import 'package:dolab_mobile/items/garments.dart';
import 'package:dolab_mobile/items/item_types.dart';
import 'package:dolab_mobile/local/wardrobe_store.dart';
import 'package:flutter_test/flutter_test.dart';

import 'fake_server.dart';

void main() {
  test("the drawings are the website's", () {
    final web = File('../web/lib/garments.ts').readAsStringSync();
    final found = {
      for (final m in RegExp(r'(\w+|\[HANGER\]): \{\s*shape: "([^"]+)",\s*folds: "([^"]+)"').allMatches(web))
        m[1] == '[HANGER]' ? hanger : m[1]!: (shape: m[2]!, folds: m[3]!),
    };
    expect(drawings, found);
    expect(drawings.keys.toSet(), {for (final t in itemTypes) t.key, hanger});
  });

  test('every drawing can be drawn and stays in its box', () {
    for (final MapEntry(:key, value: drawing) in drawings.entries) {
      for (final data in [drawing.shape, drawing.folds]) {
        final box = drawingPath(data).getBounds();
        expect(box.isEmpty, isFalse, reason: key);
        expect(box.left >= 0 && box.top >= 0 && box.right <= drawingSize.width && box.bottom <= drawingSize.height,
            isTrue, reason: '$key $box');
      }
    }
    expect(() => drawingPath('M0 0C1 1 2 2 3 3'), throwsFormatException);
  });

  test('a type and a colour are known in either language, with or without vowel marks', () {
    expect([typeKeyOf('عِمّة'), typeKeyOf('عمة'), typeKeyOf(' T-Shirt '), typeKeyOf('بدلة')], ['imma', 'imma', 'tshirt', null]);
    expect([colourKeyOf('كحلي'), colourKeyOf('Light Blue'), colourKeyOf('تركواز'), colourKeyOf(null)],
        ['navy', 'light_blue', null, null]);
    expect([garmentTone('أسود'), garmentTone('white'), garmentTone('red'), garmentTone('تركواز'), garmentTone(null)],
        [GarmentTone.dark, GarmentTone.light, GarmentTone.mid, GarmentTone.mid, GarmentTone.light]);
  });

  test('the filters work together, on words in either language', () {
    final imma = ItemOut.fromJson({...itemJson('a', 'هدية أبي', category: 'عِمّة'), 'primary_color': 'أبيض'});
    expect(itemMatches(imma, type: 'imma', colour: 'white', query: 'عمة', status: 'available'), isTrue);
    expect(itemMatches(imma, type: 'cap'), isFalse);
    expect(itemMatches(imma, colour: 'black'), isFalse);
    expect(itemMatches(imma, type: 'imma', query: 'shoes'), isFalse);
    expect(itemMatches(imma, query: '\u064B'), isFalse); // only a vowel mark
  });
}
