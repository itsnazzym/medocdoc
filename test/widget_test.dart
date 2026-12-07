import 'package:flutter_test/flutter_test.dart';
import 'package:medocdoc/main.dart';

void main() {
  testWidgets('shows the app name', (tester) async {
    await tester.pumpWidget(const MedocdocApp());
    expect(find.text('Medocdoc'), findsOneWidget);
  });
}
