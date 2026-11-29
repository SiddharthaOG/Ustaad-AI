import type { BillConfirmResponse } from "./contracts";

export interface ReceiptMeta {
  reference: string;
  issuedAt: string;
}

export function canCreateReceipt(bill: BillConfirmResponse | null): boolean {
  return Boolean(
    bill &&
      bill.total_complete &&
      bill.subtotal !== null &&
      bill.total !== null &&
      bill.items.length > 0 &&
      bill.items.every(
        (item) =>
          item.unit_price !== null &&
          !item.needs_confirmation &&
          item.line_total !== null,
      ),
  );
}

export function createReceiptMeta(now = new Date(), nonce = Math.random().toString(36).slice(2, 8)): ReceiptMeta {
  const date = `${now.getFullYear()}${String(now.getMonth() + 1).padStart(2, "0")}${String(now.getDate()).padStart(2, "0")}`;
  const suffix = nonce.replace(/[^a-z0-9]/gi, "").slice(0, 6).toUpperCase().padEnd(6, "0");
  return {
    reference: `UST-${date}-${suffix}`,
    issuedAt: now.toISOString(),
  };
}
