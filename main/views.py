import pandas as pd

from django.db.models import Avg, Count

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.authentication import TokenAuthentication

from .models import Dataset, Equipment
from .serializers import EquipmentSerializer


class AuthenticatedAPIView(APIView):
    """
    Forces Token auth + login requirement on every endpoint that inherits this.
    Fixes your STATUS=401 issue deterministically.
    """
    authentication_classes = [TokenAuthentication]
    permission_classes = [IsAuthenticated]


class UploadCSV(AuthenticatedAPIView):
    def post(self, request):
        file = request.FILES.get("file")
        if not file:
            return Response({"detail": "No file provided. Use form field name: file"}, status=400)

        # Read CSV
        try:
            df = pd.read_csv(file)
        except Exception as e:
            return Response({"detail": f"Failed to read CSV: {str(e)}"}, status=400)

        # Create dataset
        dataset = Dataset.objects.create(
            filename=file.name,
            user=request.user
        )

        # Validate required columns (matches your code expectations)
        required_cols = {"Equipment Name", "Type", "Flowrate", "Pressure", "Temperature"}
        missing = required_cols - set(df.columns)
        if missing:
            dataset.delete()
            return Response(
                {"detail": f"Missing CSV columns: {sorted(list(missing))}"},
                status=400
            )

        # Create equipment rows
        try:
            rows = [
                Equipment(
                    dataset=dataset,
                    name=r["Equipment Name"],
                    type=r["Type"],
                    flowrate=float(r["Flowrate"]),
                    pressure=float(r["Pressure"]),
                    temperature=float(r["Temperature"]),
                )
                for _, r in df.iterrows()
            ]
        except Exception as e:
            dataset.delete()
            return Response({"detail": f"Bad data in CSV rows: {str(e)}"}, status=400)

        Equipment.objects.bulk_create(rows)

        # Keep only last 5 datasets (safe delete)
        ids_to_keep = list(
            Dataset.objects.order_by("-uploaded_at").values_list("id", flat=True)[:5]
        )
        Dataset.objects.exclude(id__in=ids_to_keep).delete()

        return Response({"dataset_id": dataset.id}, status=201)


class EquipmentListAPI(AuthenticatedAPIView):
    def get(self, request):
        latest = Dataset.objects.order_by("-uploaded_at").first()
        if not latest:
            return Response({"detail": "No datasets uploaded yet."}, status=404)

        equipments = Equipment.objects.filter(dataset=latest).order_by("id")
        serializer = EquipmentSerializer(equipments, many=True)

        return Response({
            "dataset_id": latest.id,
            "filename": latest.filename,
            "uploaded_at": latest.uploaded_at,
            "equipments": serializer.data
        })


class SummaryAPI(AuthenticatedAPIView):
    def get(self, request):
        latest = Dataset.objects.order_by("-uploaded_at").first()
        if not latest:
            return Response({"detail": "No datasets uploaded yet."}, status=404)

        qs = Equipment.objects.filter(dataset=latest)

        totals = qs.count()
        avgs = qs.aggregate(
            avg_flowrate=Avg("flowrate"),
            avg_pressure=Avg("pressure"),
            avg_temperature=Avg("temperature"),
        )

        type_dist = (
            qs.values("type")
              .annotate(count=Count("id"))
              .order_by("-count")
        )

        return Response({
            "dataset_id": latest.id,
            "filename": latest.filename,
            "uploaded_at": latest.uploaded_at,
            "total_equipments": totals,
            "averages": {
                "flowrate": avgs["avg_flowrate"],
                "pressure": avgs["avg_pressure"],
                "temperature": avgs["avg_temperature"],
            },
            "type_distribution": list(type_dist),
        })


class HistoryAPI(AuthenticatedAPIView):
    def get(self, request):
        datasets = Dataset.objects.order_by("-uploaded_at")[:5]
        out = []

        for d in datasets:
            qs = Equipment.objects.filter(dataset=d)

            avgs = qs.aggregate(
                avg_flowrate=Avg("flowrate"),
                avg_pressure=Avg("pressure"),
                avg_temperature=Avg("temperature"),
            )

            type_dist = (
                qs.values("type")
                  .annotate(count=Count("id"))
                  .order_by("-count")
            )

            out.append({
                "dataset_id": d.id,
                "filename": d.filename,
                "uploaded_at": d.uploaded_at,
                "total_equipments": qs.count(),
                "averages": {
                    "flowrate": avgs["avg_flowrate"],
                    "pressure": avgs["avg_pressure"],
                    "temperature": avgs["avg_temperature"],
                },
                "type_distribution": list(type_dist),
            })

        return Response(out)


from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
from django.http import HttpResponse


class PDFReportAPI(AuthenticatedAPIView):
    def get(self, request):
        latest = Dataset.objects.order_by("-uploaded_at").first()
        if not latest:
            return Response({"detail": "No datasets available"}, status=404)

        qs = Equipment.objects.filter(dataset=latest)

        avgs = qs.aggregate(
            avg_flowrate=Avg("flowrate"),
            avg_pressure=Avg("pressure"),
            avg_temperature=Avg("temperature"),
        )

        type_dist = (
            qs.values("type")
              .annotate(count=Count("id"))
              .order_by("-count")
        )

        response = HttpResponse(content_type="application/pdf")
        response["Content-Disposition"] = "attachment; filename=equipment_report.pdf"

        doc = SimpleDocTemplate(response, pagesize=A4)
        styles = getSampleStyleSheet()
        story = []

        story.append(Paragraph("<b>Chemical Equipment Report</b>", styles["Title"]))
        story.append(Spacer(1, 12))

        story.append(Paragraph(f"<b>Filename:</b> {latest.filename}", styles["Normal"]))
        story.append(Paragraph(f"<b>Uploaded at:</b> {latest.uploaded_at}", styles["Normal"]))
        story.append(Paragraph(f"<b>Total equipments:</b> {qs.count()}", styles["Normal"]))
        story.append(Spacer(1, 12))

        story.append(Paragraph("<b>Averages</b>", styles["Heading2"]))
        story.append(Paragraph(f"Flowrate: {avgs['avg_flowrate']}", styles["Normal"]))
        story.append(Paragraph(f"Pressure: {avgs['avg_pressure']}", styles["Normal"]))
        story.append(Paragraph(f"Temperature: {avgs['avg_temperature']}", styles["Normal"]))
        story.append(Spacer(1, 12))

        story.append(Paragraph("<b>Type Distribution</b>", styles["Heading2"]))
        for t in type_dist:
            story.append(Paragraph(f"{t['type']}: {t['count']}", styles["Normal"]))

        doc.build(story)
        return response
