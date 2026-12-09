"""Reconciliation serializers + views + urls."""
import csv

from django.http import HttpResponse
from rest_framework import generics, serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.identity.permissions import IsOrgMember
from apps.organizations.models import Organization
from apps.permissions.api import require
from apps.reconciliation.models import (BankStatement, ReconciliationMatch,
                                         ReconciliationRun)
from apps.reconciliation.services import run_reconciliation


class BankStatementSerializer(serializers.ModelSerializer):
    class Meta:
        model = BankStatement
        fields = ["id", "merchant", "statement_date", "utr", "description",
                  "amount_minor", "currency", "direction", "raw", "imported_at"]
        read_only_fields = ["id", "merchant", "imported_at"]


class ReconciliationRunSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReconciliationRun
        fields = ["id", "merchant", "period_start", "period_end", "status",
                  "total_expected", "total_matched", "total_unmatched",
                  "discrepancies_minor", "summary", "started_at", "finished_at", "created_at"]
        read_only_fields = ["id", "merchant", "status", "total_expected",
                            "total_matched", "total_unmatched", "discrepancies_minor",
                            "summary", "started_at", "finished_at", "created_at"]


class ReconciliationMatchSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReconciliationMatch
        fields = ["id", "run", "match_type", "transaction", "settlement",
                  "bank_statement", "expected_minor", "actual_minor",
                  "discrepancy_minor", "is_matched", "notes", "created_at"]
        read_only_fields = ["id", "created_at"]


class RunReconView(APIView):
    """POST /reconciliation/run/ — execute a reconciliation run for a date range."""
    permission_classes = [IsAuthenticated, IsOrgMember, require("reconciliation.run")]

    def post(self, request):
        from apps.merchants.models import Merchant
        from datetime import date as _date
        orgs = Organization.objects.filter(members__user=request.user)
        merchant_id = request.data.get("merchant_id")
        period_start = request.data.get("period_start")
        period_end = request.data.get("period_end")
        merchant = Merchant.objects.filter(id=merchant_id, organization__in=orgs).first()
        if not merchant:
            return Response({"error": {"code": "not_found", "message": "merchant not found"}}, status=404)
        run = run_reconciliation(merchant, _date.fromisoformat(period_start), _date.fromisoformat(period_end))
        return Response(ReconciliationRunSerializer(run).data, status=201)


class ReconciliationRunListView(generics.ListAPIView):
    serializer_class = ReconciliationRunSerializer
    permission_classes = [IsAuthenticated, IsOrgMember, require("reconciliation.read")]

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return ReconciliationRun.objects.filter(merchant__organization__in=orgs).distinct()


class ReconciliationRunDetailView(generics.RetrieveAPIView):
    serializer_class = ReconciliationRunSerializer
    permission_classes = [IsAuthenticated, IsOrgMember, require("reconciliation.read")]
    lookup_field = "id"

    def get_queryset(self):
        orgs = Organization.objects.filter(members__user=self.request.user)
        return ReconciliationRun.objects.filter(merchant__organization__in=orgs).distinct()


class UnmatchedReportView(APIView):
    """GET /reconciliation/runs/{id}/unmatched/ — list unmatched items for a run."""
    permission_classes = [IsAuthenticated, IsOrgMember, require("reconciliation.read")]

    def get(self, request, id):
        qs = ReconciliationMatch.objects.filter(run_id=id, is_matched=False)
        return Response(ReconciliationMatchSerializer(qs, many=True).data)


class ExportReportView(APIView):
    """GET /reconciliation/runs/{id}/export/ — CSV export of matches."""
    permission_classes = [IsAuthenticated, IsOrgMember, require("reconciliation.export")]

    def get(self, request, id):
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = f"attachment; filename=reconciliation_{id}.csv"
        writer = csv.writer(response)
        writer.writerow(["match_id", "type", "transaction_id", "settlement_id",
                         "bank_statement_id", "expected_minor", "actual_minor",
                         "discrepancy_minor", "is_matched"])
        for m in ReconciliationMatch.objects.filter(run_id=id):
            writer.writerow([str(m.id), m.match_type, m.transaction_id, m.settlement_id,
                             m.bank_statement_id, m.expected_minor, m.actual_minor,
                             m.discrepancy_minor, m.is_matched])
        return response
