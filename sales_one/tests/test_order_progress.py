import unittest

from sales_one.order_progress import progress


def line(name: str, qty: float, item: str = "NOVA", uom: str = "Kgs") -> dict:
	return {"name": name, "item_code": item, "item_name": item, "stock_qty": qty, "stock_uom": uom}


def invoice(detail: str | None, qty: float, item: str = "NOVA") -> dict:
	return {
		"sales_order": "SO-1",
		"so_detail": detail,
		"item_code": item,
		"stock_qty": qty,
		"posting_date": "2026-12-20",
	}


def result(lines, rows, status="To Deliver and Bill") -> dict:
	return progress(lines, rows, {"name": "SO-1", "status": status})


class TestOrderProgress(unittest.TestCase):
	def test_five_percent_short_is_delivered(self):
		for qty, percent, complete in ((0, 0, False), (60, 60, False), (94.9, 94, False), (95, 100, True)):
			found = result([line("a", 100)], [invoice("a", qty)] if qty else [])
			self.assertEqual((found["percent"], found["complete"]), (percent, complete), qty)

	def test_more_than_ordered(self):
		for qty, over in ((105, False), (105.1, True)):
			found = result([line("a", 100)], [invoice("a", qty)])
			self.assertEqual((found["percent"], found["lines"][0]["over"]), (100, over))

	def test_too_much_of_one_does_not_cover_another(self):
		found = result([line("a", 100), line("b", 100, "T815")], [invoice("a", 200)])
		self.assertEqual((found["percent"], found["complete"]), (50, False))

	def test_never_100_while_a_line_is_missing(self):
		found = result([line("a", 1000), line("b", 1, "T815")], [invoice("a", 1000)])
		self.assertEqual((found["percent"], found["complete"]), (99, False))

	def test_goods_returned_are_taken_off(self):
		self.assertEqual(result([line("a", 100)], [invoice("a", 100), invoice("a", -40)])["percent"], 60)

	def test_kilos_and_pieces_count_line_by_line(self):
		found = result([line("a", 1000), line("b", 10, "TAG", "Pcs")], [invoice("b", 10, "TAG")])
		self.assertEqual(found["percent"], 50)

	def test_an_invoice_without_the_order_line_goes_by_item(self):
		found = result([line("a", 100), line("b", 50)], [invoice(None, 120)])
		self.assertEqual([row["delivered"] for row in found["lines"]], [100, 20])

	def test_a_line_taken_off_the_order_is_not_waited_for(self):
		found = result([line("a", 100), line("b", 0.001, "T815")], [invoice("a", 98)])
		self.assertEqual((found["percent"], len(found["lines"])), (100, 1))

	def test_a_closed_order_keeps_its_share(self):
		found = result([line("a", 100)], [invoice("a", 92)], "Closed")
		self.assertEqual((found["percent"], found["closed"], found["complete"]), (92, True, False))
