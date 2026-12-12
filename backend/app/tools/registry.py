from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass

from pydantic import BaseModel, ValidationError
from sqlalchemy.orm import Session

from app.tools.analysis import (
    check_duplicate_payment,
    compare_supplier_bank,
    reconcile_invoice,
    search_procurement_policies,
)
from app.tools.context import ToolContext
from app.tools.evidence import ToolAuthorizationError
from app.tools.retrieval import (
    get_evidence_record,
    get_goods_receipt_context,
    get_invoice_context,
    get_payment_history,
    get_purchase_order_context,
    get_supplier_context,
    search_historical_invoices,
)
from app.tools.schemas import (
    BankComparisonResult,
    DuplicateCheckResult,
    EmptyToolInput,
    EvidenceLookupInput,
    EvidenceRecordResult,
    HistoricalInvoiceCollectionResult,
    HistoricalInvoiceSearchInput,
    InvoiceContextResult,
    PaymentHistoryResult,
    PolicySearchInput,
    PolicySearchResult,
    PurchaseOrderResult,
    ReceiptCollectionResult,
    ReconciliationToolResult,
    SupplierResult,
    ToolError,
    ToolStatus,
)

logger = logging.getLogger("resolveops.tools")
ToolHandler = Callable[[Session, ToolContext, BaseModel], BaseModel]


class ToolNotAllowedError(LookupError):
    pass


@dataclass(frozen=True, slots=True)
class ToolDefinition:
    name: str
    description: str
    input_model: type[BaseModel]
    output_model: type[BaseModel]
    handler: ToolHandler
    read_only: bool = True


class ToolRegistry:
    def __init__(self, definitions: list[ToolDefinition]) -> None:
        names = [definition.name for definition in definitions]
        if len(names) != len(set(names)):
            raise ValueError("Tool names must be unique")
        self._definitions = {definition.name: definition for definition in definitions}

    def get(self, name: str) -> ToolDefinition:
        try:
            return self._definitions[name]
        except KeyError as exc:
            raise ToolNotAllowedError("Tool is not allowlisted") from exc

    def export_catalog(self) -> list[dict]:
        return [
            {
                "name": definition.name,
                "description": definition.description,
                "readOnly": definition.read_only,
                "inputSchema": definition.input_model.model_json_schema(mode="validation"),
                "outputSchema": definition.output_model.model_json_schema(mode="serialization"),
            }
            for definition in self._definitions.values()
        ]

    def execute(
        self,
        db: Session,
        context: ToolContext,
        name: str,
        arguments: dict,
    ) -> BaseModel:
        definition = self.get(name)
        try:
            tool_input = definition.input_model.model_validate(arguments)
        except ValidationError:
            return definition.output_model(
                status=ToolStatus.INVALID_INPUT,
                error=ToolError(code="INVALID_INPUT", message="Tool arguments were rejected"),
            )
        try:
            result = definition.handler(db, context, tool_input)
            return definition.output_model.model_validate(result.model_dump())
        except ToolAuthorizationError:
            return definition.output_model(
                status=ToolStatus.UNAUTHORIZED,
                error=ToolError(code="UNAUTHORIZED", message="Tool context is not authorized"),
            )
        except Exception:
            logger.error("Deterministic tool execution failed", extra={"tool_name": name})
            return definition.output_model(
                status=ToolStatus.OPERATIONAL_FAILURE,
                error=ToolError(code="OPERATIONAL_FAILURE", message="Tool execution failed safely"),
            )


BUSINESS_TOOL_REGISTRY = ToolRegistry(
    [
        ToolDefinition(
            "get_invoice_context",
            "Retrieve the scoped invoice, line items, and masked supplier context.",
            EmptyToolInput,
            InvoiceContextResult,
            get_invoice_context,
        ),
        ToolDefinition(
            "get_purchase_order",
            "Retrieve the purchase order and line items linked to the scoped invoice.",
            EmptyToolInput,
            PurchaseOrderResult,
            get_purchase_order_context,
        ),
        ToolDefinition(
            "get_goods_receipts",
            "Retrieve bounded goods receipts associated with the scoped purchase order.",
            EmptyToolInput,
            ReceiptCollectionResult,
            get_goods_receipt_context,
        ),
        ToolDefinition(
            "get_supplier",
            "Retrieve the scoped supplier with masked banking data and untrusted note.",
            EmptyToolInput,
            SupplierResult,
            get_supplier_context,
        ),
        ToolDefinition(
            "get_payment_history",
            "Retrieve relevant historical payment evidence for the scoped invoice identity.",
            EmptyToolInput,
            PaymentHistoryResult,
            get_payment_history,
        ),
        ToolDefinition(
            "search_historical_invoices",
            "Search bounded historical invoices for the scoped supplier, "
            "excluding the current invoice.",
            HistoricalInvoiceSearchInput,
            HistoricalInvoiceCollectionResult,
            search_historical_invoices,
        ),
        ToolDefinition(
            "get_evidence_record",
            "Retrieve one allowlisted evidence record related to the scoped case.",
            EvidenceLookupInput,
            EvidenceRecordResult,
            get_evidence_record,
        ),
        ToolDefinition(
            "reconcile_invoice",
            "Deterministically reconcile invoice, order, receipt, and payment evidence.",
            EmptyToolInput,
            ReconciliationToolResult,
            reconcile_invoice,
        ),
        ToolDefinition(
            "check_duplicate_payment",
            "Classify bounded historical invoices and distinguish paid duplicate risk.",
            EmptyToolInput,
            DuplicateCheckResult,
            check_duplicate_payment,
        ),
        ToolDefinition(
            "compare_supplier_bank",
            "Compare only masked supplier and invoice bank fingerprints safely.",
            EmptyToolInput,
            BankComparisonResult,
            compare_supplier_bank,
        ),
        ToolDefinition(
            "search_procurement_policies",
            "Rank bounded procurement policy excerpts using deterministic lexical relevance.",
            PolicySearchInput,
            PolicySearchResult,
            search_procurement_policies,
        ),
    ]
)


def execute_tool(
    db: Session,
    context: ToolContext,
    name: str,
    arguments: dict,
) -> BaseModel:
    return BUSINESS_TOOL_REGISTRY.execute(db, context, name, arguments)
