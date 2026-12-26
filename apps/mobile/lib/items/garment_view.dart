import 'package:material_ui/material_ui.dart';

import '../theme.dart';
import 'garments.dart';

/// Where an item's picture goes: its photo, or its drawing while there is none or it cannot be
/// loaded. Decoration: the item's name beside it says what it is.
class GarmentView extends StatelessWidget {
  const GarmentView({super.key, required this.type, this.colour, this.photoUrl});

  final String type;
  final String? colour;
  final String? photoUrl;

  @override
  Widget build(BuildContext context) {
    final drawing = Padding(
      padding: const EdgeInsets.all(DolabSpace.s),
      child: FittedBox(
        child: CustomPaint(
          size: drawingSize,
          painter: _GarmentPainter(drawings[typeKeyOf(type) ?? hanger]!, garmentTone(colour)),
        ),
      ),
    );
    return ExcludeSemantics(
      child: DecoratedBox(
        decoration: const BoxDecoration(gradient: DolabGradients.photo),
        child: photoUrl == null
            ? drawing
            : Image.network(photoUrl!, fit: BoxFit.cover, gaplessPlayback: true,
                errorBuilder: (context, error, stack) => drawing),
      ),
    );
  }
}

class _GarmentPainter extends CustomPainter {
  const _GarmentPainter(this.drawing, this.tone);

  final Drawing drawing;
  final GarmentTone tone;

  @override
  void paint(Canvas canvas, Size size) {
    final shape = drawingPath(drawing.shape);
    canvas.drawPath(shape, Paint()..shader = DolabGradients.garment(tone.name).createShader(shape.getBounds()));
    final line = Paint()
      ..style = PaintingStyle.stroke
      ..strokeJoin = StrokeJoin.round
      ..strokeCap = StrokeCap.round;
    canvas.drawPath(shape, line
      ..strokeWidth = 2
      ..color = DolabColors.primary);
    canvas.drawPath(drawingPath(drawing.folds), line
      ..strokeWidth = 1.5
      ..color = (tone == GarmentTone.dark ? DolabColors.textDisabled : DolabColors.primary).withValues(alpha: 0.75));
  }

  @override
  bool shouldRepaint(_GarmentPainter old) => old.drawing != drawing || old.tone != tone;
}
