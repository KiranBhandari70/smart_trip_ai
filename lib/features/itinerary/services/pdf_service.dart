import 'dart:io';

import 'package:path_provider/path_provider.dart';
import 'package:pdf/widgets.dart' as pw;

class PdfService {
  static Future<File> generateTripPdf(
      Map<String, dynamic> itinerary) async {

    final pdf = pw.Document();

    pdf.addPage(
      pw.MultiPage(
        build: (context) {
          return [
            pw.Text(
              itinerary['title'] ?? 'Trip Itinerary',
              style: pw.TextStyle(
                fontSize: 24,
                fontWeight: pw.FontWeight.bold,
              ),
            ),

            pw.SizedBox(height: 10),

            pw.Text(itinerary['summary'] ?? ""),

            pw.SizedBox(height: 20),

            ...List.generate(
              (itinerary['days'] as List).length,
                  (index) {
                final day = itinerary['days'][index];

                return pw.Column(
                  crossAxisAlignment: pw.CrossAxisAlignment.start,
                  children: [

                    pw.Header(
                      level: 1,
                      text: "Day ${day['day']}",
                    ),

                    ...List.generate(
                      (day['activities'] as List).length,
                          (i) {
                        final act = day['activities'][i];

                        return pw.Bullet(
                          text:
                          "${act['startTime']} - ${act['title']}\n${act['description']}",
                        );
                      },
                    ),

                    pw.SizedBox(height: 10),
                  ],
                );
              },
            ),

            pw.Divider(),

            pw.Text(
              "Estimated Budget: NPR ${itinerary['estimatedBudget']}",
            ),
          ];
        },
      ),
    );

    final directory = await getApplicationDocumentsDirectory();

    final file = File("${directory.path}/trip_itinerary.pdf");

    await file.writeAsBytes(await pdf.save());

    return file;
  }
}