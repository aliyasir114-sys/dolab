// The Android launcher icon must stay the approved web icon
// (apps/web/app/icon.svg, notice #116). tool/launcher_icon.py makes it;
// these tests fail if the Android files drift from the SVG.

import 'dart:io';
import 'dart:math' as math;

import 'package:flutter_test/flutter_test.dart';

const res = 'android/app/src/main/res';

String read(String path) => File(path).readAsStringSync();

String attr(String xml, String name) =>
    RegExp('$name="([^"]+)"').firstMatch(xml)!.group(1)!;

void main() {
  final svg = read('../web/app/icon.svg');
  final svgPath = RegExp(r'<path [^>]*\bd="([^"]+)"').firstMatch(svg)!.group(1)!;
  final foreground = read('$res/drawable/ic_launcher_foreground.xml');

  test('the foreground is the SVG drawing, unchanged', () {
    expect(attr(foreground, 'android:pathData'), svgPath);
    expect(attr(foreground, 'android:fillType'), 'evenOdd');
    expect(attr(foreground, 'android:fillColor'), '@color/dolab_white');
    expect(svg, contains('fill-rule="evenodd"'));
  });

  test('the drawing stays inside the safe zone, centred', () {
    final scale = double.parse(attr(foreground, 'android:scaleX'));
    expect(double.parse(attr(foreground, 'android:scaleY')), scale);
    final tx = double.parse(attr(foreground, 'android:translateX'));
    final ty = double.parse(attr(foreground, 'android:translateY'));
    final nums = RegExp(r'-?\d+(?:\.\d+)?')
        .allMatches(svgPath)
        .map((m) => double.parse(m.group(0)!))
        .toList();
    var reach = 0.0;
    for (var i = 0; i + 1 < nums.length; i += 2) {
      final x = nums[i] * scale + tx - 54;
      final y = nums[i + 1] * scale + ty - 54;
      reach = math.max(reach, math.sqrt(x * x + y * y));
    }
    // 66dp safe zone on the 108dp canvas: every launcher mask keeps it whole.
    expect(reach, lessThanOrEqualTo(33.001));
    expect(reach, greaterThan(32.9));
  });

  test('the adaptive icon uses DOLAB black and the foreground', () {
    final adaptive = read('$res/mipmap-anydpi-v26/ic_launcher.xml');
    expect(adaptive, contains('<background android:drawable="@color/dolab_black" />'));
    expect(adaptive, contains('<foreground android:drawable="@drawable/ic_launcher_foreground" />'));
    expect(adaptive, contains('<monochrome android:drawable="@drawable/ic_launcher_foreground" />'));
    final colors = read('$res/values/colors.xml');
    expect(colors, contains('<color name="dolab_black">#080808</color>'));
    expect(colors, contains('<color name="dolab_white">#F5F5F5</color>'));
    expect(read('android/app/src/main/AndroidManifest.xml'),
        contains('android:icon="@mipmap/ic_launcher"'));
  });

  test('every density has a legacy PNG of the right size', () {
    const sizes = {'mdpi': 48, 'hdpi': 72, 'xhdpi': 96, 'xxhdpi': 144, 'xxxhdpi': 192};
    sizes.forEach((density, px) {
      final bytes = File('$res/mipmap-$density/ic_launcher.png').readAsBytesSync();
      // PNG IHDR: width and height are big-endian at bytes 16 and 20.
      int be(int o) => (bytes[o] << 24) | (bytes[o + 1] << 16) | (bytes[o + 2] << 8) | bytes[o + 3];
      expect([be(16), be(20)], [px, px], reason: density);
    });
  });
}
