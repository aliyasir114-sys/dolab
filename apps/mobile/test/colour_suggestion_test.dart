import 'package:dolab_api/dolab_api.dart';
import 'package:dolab_mobile/items/colour_suggestion.dart';
import 'package:flutter_test/flutter_test.dart';

PhotoAnalysisOut reading(double? confidence, {List<String> quality = const []}) => PhotoAnalysisOut.fromJson({
      'colors': [
        {'key': 'navy', 'name_ar': 'كحلي', 'name_en': 'Navy', 'share': 0.8},
        {'key': 'white', 'name_ar': 'أبيض', 'name_en': 'White', 'share': 0.2},
      ],
      'color_confidence': confidence,
      'quality': quality,
      'item_separated': true,
    });

void main() {
  test('confidence is worded high, medium or low, as on the website', () {
    expect(confidenceLevel(0.9), 'high');
    expect(confidenceLevel(0.75), 'high');
    expect(confidenceLevel(0.6), 'medium');
    expect(confidenceLevel(0.49), 'low');
    expect(confidenceLevel(null), 'low');
  });

  test('the field is filled in the screen language, and not when the reading is unsure', () {
    expect(colourToFill(reading(0.8), arabic: true), 'كحلي');
    expect(colourToFill(reading(0.8), arabic: false), 'Navy');
    expect(colourToFill(reading(0.3), arabic: false), isNull);
  });

  test('keeping the suggestion sends its confidence and the other colours', () {
    expect(colourFields('Navy', reading(0.8), arabic: false),
        {'color_confirmed': true, 'color_confidence': 0.8, 'secondary_colors': ['White']});
  });

  test('picking another suggested colour confirms it, without the main colour\'s confidence', () {
    expect(colourFields('أبيض', reading(0.8), arabic: true),
        {'color_confirmed': true, 'color_confidence': null, 'secondary_colors': ['كحلي']});
  });

  test('a typed colour is confirmed with no confidence; no reading or no colour sends nothing', () {
    expect(colourFields('Red', reading(0.8), arabic: false), {'color_confirmed': true, 'color_confidence': null});
    expect(colourFields('Navy', null, arabic: false), isEmpty);
    expect(colourFields(null, reading(0.8), arabic: false), isEmpty);
  });
}
