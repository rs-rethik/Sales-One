// An order made from a deal is held to it: the same items, each quantity within a few percent. The server
// decides (sales_one/selling.py); this shows it while the quantity is typed.

const round = (value) => Math.round(value * 1000) / 1000;

// what the order may take of a deal's quantity
export function allowed(qty, tolerance) {
	const slack = round((Math.abs(qty) * tolerance) / 100);
	return { from: round(qty - slack), to: round(qty + slack) };
}

// each line of the order with the deal's quantity for it: { qty, from, to, off }, or null without one.
// An item on two lines of a deal is matched smallest to smallest, as the server does.
export function dealLimits(rule, lines) {
	const left = {};
	for (const line of rule.lines) (left[line.item_code] ||= []).push(line.qty);
	for (const quantities of Object.values(left)) quantities.sort((a, b) => a - b);
	const limits = lines.map(() => null);
	lines
		.map((line, index) => ({ line, index, qty: Number(line.qty) || 0 }))
		.sort((a, b) => a.qty - b.qty)
		.forEach(({ line, index, qty }) => {
			const wanted = left[line.item_code]?.shift();
			if (wanted == null) return;
			const range = allowed(wanted, rule.tolerance);
			limits[index] = { qty: wanted, ...range, off: qty < range.from || qty > range.to };
		});
	return limits;
}

// the deal's items that no line of the order has
export function notOrdered(rule, lines) {
	const have = lines.map((line) => line.item_code);
	return rule.lines
		.map((line) => line.item_code)
		.filter((code) => {
			const at = have.indexOf(code);
			if (at >= 0) have.splice(at, 1);
			return at < 0;
		});
}
