import { formatCurrency, formatDateTime, formatStatus } from "../format";
import type { CaseRecords } from "../types";

export function Records({ records }: { records: CaseRecords }) {
  const invoiceLines = records.invoice.lineItems;
  const orderLines = records.purchaseOrder.lineItems;
  const receiptLines = records.receipts.data.flatMap(
    (receipt) => receipt.lineItems,
  );
  const lineCount = Math.max(invoiceLines.length, orderLines.length, 1);
  const currency = records.invoice.currency;

  return (
    <section className="records-section" aria-labelledby="records-title">
      <div className="section-heading">
        <div>
          <p className="eyebrow">Source records</p>
          <h2 id="records-title">Three-way record comparison</h2>
        </div>
        <span className="record-version">
          Evidence version {records.detail.evidenceVersion}
        </span>
      </div>
      <div className="table-scroll">
        <table className="comparison-table">
          <caption>Invoice, purchase order and goods receipt lines</caption>
          <thead>
            <tr>
              <th scope="col">Line</th>
              <th scope="col">Invoice</th>
              <th scope="col">Purchase order</th>
              <th scope="col">Goods received</th>
            </tr>
          </thead>
          <tbody>
            {Array.from({ length: lineCount }, (_, index) => {
              const invoice = invoiceLines[index];
              const order = orderLines[index];
              const receipt = receiptLines[index];
              return (
                <tr key={index}>
                  <th scope="row">{index + 1}</th>
                  <td>
                    <strong>
                      {invoice ? invoice.description : "Missing line"}
                    </strong>
                    {invoice && (
                      <span>
                        {invoice.invoicedQuantity} units ×{" "}
                        {formatCurrency(invoice.unitPrice, currency)}
                      </span>
                    )}
                  </td>
                  <td>
                    <strong>{order ? order.sku : "Missing order line"}</strong>
                    {order && (
                      <span>
                        {order.orderedQuantity} units ×{" "}
                        {formatCurrency(order.unitPrice, currency)}
                      </span>
                    )}
                  </td>
                  <td>
                    <strong>
                      {receipt
                        ? `${receipt.receivedQuantity} units`
                        : "Receipt missing"}
                    </strong>
                    <span>
                      {receipt
                        ? "Recorded receipt evidence"
                        : "Quantity unknown"}
                    </span>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <div className="record-summary-grid">
        <article>
          <span>Invoice</span>
          <strong>{records.invoice.invoiceNumber}</strong>
          <small>
            {formatCurrency(records.invoice.totalAmount, currency)} ·{" "}
            {formatStatus(records.invoice.status)}
          </small>
        </article>
        <article>
          <span>Purchase order</span>
          <strong>{records.purchaseOrder.orderNumber}</strong>
          <small>{orderLines.length} line item(s)</small>
        </article>
        <article>
          <span>Supplier</span>
          <strong>{records.supplier.displayName}</strong>
          <small>
            Bank fingerprint {records.supplier.bankFingerprintMasked}
          </small>
        </article>
        <article>
          <span>Related payments</span>
          <strong>{records.payments.data.length} record(s)</strong>
          {records.payments.data.length === 0 ? (
            <small>No matching historical payments</small>
          ) : (
            <ul className="payment-list">
              {records.payments.data.map((payment) => (
                <li key={payment.id}>
                  <span>{payment.paymentReference}</span>
                  <small>
                    {formatCurrency(payment.amount, payment.currency)} ·{" "}
                    {formatStatus(payment.state)} ·{" "}
                    {formatDateTime(payment.paidAt)}
                  </small>
                </li>
              ))}
            </ul>
          )}
        </article>
      </div>
      {records.supplier.untrustedNote !== null &&
        records.supplier.untrustedNote !== undefined && (
          <details className="untrusted-note">
            <summary>Supplier note · untrusted content</summary>
            <p>{records.supplier.untrustedNote}</p>
          </details>
        )}
    </section>
  );
}
