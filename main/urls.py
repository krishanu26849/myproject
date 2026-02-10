from django.urls import path
from .views import UploadCSV, EquipmentListAPI, SummaryAPI, HistoryAPI, PDFReportAPI

urlpatterns = [
    path("upload/", UploadCSV.as_view(), name="upload_csv"),
    path("equipments/", EquipmentListAPI.as_view(), name="equipment_list"),
    path("summary/", SummaryAPI.as_view(), name="summary"),
    path("history/", HistoryAPI.as_view(), name="history"),
    path("report/", PDFReportAPI.as_view(), name="pdf_report"),
]
