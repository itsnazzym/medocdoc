import 'package:material_ui/material_ui.dart';

void main() => runApp(const MedocdocApp());

class MedocdocApp extends StatelessWidget {
  const MedocdocApp({super.key});

  @override
  Widget build(BuildContext context) {
    return const MaterialApp(
      title: 'Medocdoc',
      home: Scaffold(body: Center(child: Text('Medocdoc'))),
    );
  }
}
