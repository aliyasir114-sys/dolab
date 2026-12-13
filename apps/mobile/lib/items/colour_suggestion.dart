import 'package:dolab_api/dolab_api.dart';

/// The colour reading of a photo, worded as the website words it (apps/web/lib/colour-suggestion.ts,
/// phase 2, W3 and W4). The reading is a suggestion: the person keeps it or corrects it.

/// How the app words a confidence: high, medium or low.
String confidenceLevel(double? confidence) {
  if (confidence == null) return 'low';
  if (confidence >= 0.75) return 'high';
  return confidence >= 0.5 ? 'medium' : 'low';
}

/// The colour's name in the screen's language: what the colour field shows and saves.
String colourName(SuggestedColor colour, {required bool arabic}) => arabic ? colour.nameAr : colour.nameEn;

/// The colour to put in an empty colour field: the main suggestion, unless the reading is too unsure
/// to be worth showing as an answer (the chips still offer it).
String? colourToFill(PhotoAnalysisOut analysis, {required bool arabic}) {
  if (analysis.colors.isEmpty || confidenceLevel(analysis.colorConfidence) == 'low') return null;
  return colourName(analysis.colors.first, arabic: arabic);
}

/// The colour fields to send with the item, once the person has seen the suggestion. The colour is
/// confirmed: they kept it or changed it. The reading's confidence only applies to its own main
/// colour; a colour they picked or typed has none.
Map<String, Object?> colourFields(String? colour, PhotoAnalysisOut? analysis, {required bool arabic}) {
  if (analysis == null || colour == null || colour.isEmpty) return const {};
  final names = [for (final c in analysis.colors) colourName(c, arabic: arabic)];
  final chosen = names.indexOf(colour);
  if (chosen == -1) return const {'color_confirmed': true, 'color_confidence': null};
  return {
    'color_confirmed': true,
    'color_confidence': chosen == 0 ? analysis.colorConfidence : null,
    'secondary_colors': [
      for (var i = 0; i < names.length; i++)
        if (i != chosen) names[i],
    ],
  };
}
