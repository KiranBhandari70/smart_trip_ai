// PDF layout builder for the recommended hotel and accommodation page in Smart Trip AI.
// Renders hotel name, rating, nightly price, stay cost, address, and amenities list.

import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;
import '../../../core/constants/pdf_assets.dart';
import '../../../core/constants/pdf_theme.dart';
import 'footer.dart';

// Builds the A4 PDF page displaying the recommended hotel or a fallback message.
pw.Page buildHotelPage(Map<String, dynamic> itinerary) {
  // Look up accommodation details from top-level fields or nested AI output.
  final aiResult = itinerary["aiResult"];
  final hotel =
      itinerary["accommodation"] ??
      itinerary["hotel"] ??
      (aiResult is Map ? aiResult["accommodation"] : null);

  return pw.Page(
    pageTheme: pw.PageTheme(
      pageFormat: PdfPageFormat.a4,
      margin: const pw.EdgeInsets.all(35),
    ),
    build: (context) {
      return pw.Column(
        crossAxisAlignment: pw.CrossAxisAlignment.start,
        children: [
          pw.Text("Recommended Accommodation", style: PdfTheme.title()),
          pw.SizedBox(height: 25),
          // Show a fallback line when no hotel was returned, otherwise render the hotel card.
          if (hotel == null || hotel is! Map)
            pw.Text(
              "No accommodation recommendation available.",
              style: PdfTheme.body(),
            )
          else
            _hotelCard(Map<String, dynamic>.from(hotel)),
          pw.Spacer(),
          pw.Divider(),
          buildFooter(context),
        ],
      );
    },
  );
}

// Helper widget that builds the bordered detail card for the recommended hotel.
pw.Widget _hotelCard(Map<String, dynamic> hotel) {
  return pw.Container(
    width: double.infinity,
    padding: const pw.EdgeInsets.all(20),
    decoration: PdfTheme.cardDecoration(),
    child: pw.Column(
      crossAxisAlignment: pw.CrossAxisAlignment.start,
      children: [
        // Hotel title and key details such as rating, nightly rate, and address.
        pw.Text(
          (hotel["name"] ?? hotel["hotel_name"] ?? "Recommended accommodation")
              .toString(),
          style: pw.TextStyle(font: PdfAssets.bold, fontSize: 20),
        ),
        pw.SizedBox(height: 15),
        _infoRow(
          "Rating",
          (hotel["star_rating"] ??
                      hotel["review_rating"] ??
                      hotel["rating"] ??
                      hotel["rating_score"])
                  ?.toString() ??
              "-",
        ),
        _infoRow(
          "Price",
          "NPR ${hotel["price_per_night"] ?? hotel["price_per_night_npr"] ?? "-"} / night",
        ),
        _infoRow(
          "Address",
          ((hotel["address"]?.toString().trim().isNotEmpty == true)
                  ? hotel["address"]
                  : (hotel["city"] ?? hotel["location"] ?? "-"))
              .toString(),
        ),
        // Optional rows for distance, room type, total stay cost, and price source.
        if (hotel["distance_km"] != null)
          _infoRow("Distance", "${hotel["distance_km"]} km"),
        if (hotel["room_name"] != null)
          _infoRow("Room", hotel["room_name"].toString()),
        if (hotel["total_cost_npr"] != null)
          _infoRow(
            "Stay total",
            "NPR ${hotel["total_cost_npr"]} for ${hotel["nights"] ?? ""} nights",
          ),
        if (hotel["price_source"] != null)
          _infoRow("Price source", hotel["price_source"].toString()),
        // List hotel amenities as bullet points when available.
        if (hotel["amenities"] is List &&
            (hotel["amenities"] as List).isNotEmpty) ...[
          pw.SizedBox(height: 20),
          pw.Text("Amenities", style: PdfTheme.heading()),
          pw.SizedBox(height: 10),
          ...(hotel["amenities"] as List<dynamic>).map(
            (item) => pw.Padding(
              padding: const pw.EdgeInsets.only(bottom: 4),
              child: pw.Text("• $item", style: PdfTheme.body()),
            ),
          ),
        ],
      ],
    ),
  );
}

// Helper widget that formats a label-and-value row inside the hotel PDF card.
pw.Widget _infoRow(String title, String value) {
  return pw.Padding(
    padding: const pw.EdgeInsets.only(bottom: 10),
    child: pw.Row(
      crossAxisAlignment: pw.CrossAxisAlignment.start,
      children: [
        pw.SizedBox(
          width: 90,
          child: pw.Text(title, style: PdfTheme.heading()),
        ),
        pw.Expanded(child: pw.Text(value, style: PdfTheme.body())),
      ],
    ),
  );
}
