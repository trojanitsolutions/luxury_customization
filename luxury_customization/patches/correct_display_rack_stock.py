import frappe
from frappe.utils import flt

WAREHOUSE = "LUXURY MAIN WAREHOUSE - LSG"
DISPLAY = "DISPLAY"  # name of both the rack and the shelf


def execute():
	# Rack and shelf columns come from the Inventory Dimension fixtures, so a new site may not have them yet.
	if not frappe.db.has_column("Stock Ledger Entry", "rack") or not frappe.db.has_column(
		"Stock Ledger Entry", "shelf"
	):
		return

	rows = _remove_from_display("LXJ-175", 2) + _remove_all("LXS-255")
	if not rows:
		return

	entry = frappe.new_doc("Stock Entry")
	entry.stock_entry_type = "Material Issue"
	entry.purpose = "Material Issue"
	entry.company = frappe.db.get_value("Warehouse", rows[0]["s_warehouse"], "company")
	entry.remarks = "Stock correction: " + ", ".join(
		f"{row['item_code']} -{row['qty']:g} ({row['rack']} / {row['shelf']})" for row in rows
	)
	for row in rows:
		entry.append("items", row)
	entry.insert()
	entry.submit()
	print(f"Created {entry.name}. {entry.remarks}")


def _remove_from_display(item_code, qty):
	for balance in _get_balances(item_code):
		if (balance.warehouse, balance.rack, balance.shelf) == (WAREHOUSE, DISPLAY, DISPLAY):
			if flt(balance.qty) >= qty:
				return [_issue_row(item_code, balance, qty)]
	print(f"Skipped {item_code}: fewer than {qty} in rack {DISPLAY}, shelf {DISPLAY}")
	return []


def _remove_all(item_code):
	return [_issue_row(item_code, balance, balance.qty) for balance in _get_balances(item_code)]


def _get_balances(item_code):
	return frappe.db.sql(
		"""select warehouse, rack, shelf, sum(actual_qty) as qty
		from `tabStock Ledger Entry`
		where item_code = %s and is_cancelled = 0
		group by warehouse, rack, shelf
		having sum(actual_qty) > 0""",
		(item_code,),
		as_dict=True,
	)


def _issue_row(item_code, balance, qty):
	return {
		"item_code": item_code,
		"qty": flt(qty),
		"s_warehouse": balance.warehouse,
		"rack": balance.rack,
		"shelf": balance.shelf,
	}
