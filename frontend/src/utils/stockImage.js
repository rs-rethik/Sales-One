// The stock list as a picture to send: the same lines as the text, with each colour's dot. Drawn on
// a canvas, so nothing leaves the phone until the Sales Person sends it.
import { customerQuantity } from "@/utils/stockShare";

const WIDTH = 720;
const PAD = 40;
const ROW = 56;
const FONT = "Inter, system-ui, -apple-system, Segoe UI, Roboto, sans-serif";
const INK = "#111b21";
const MUTED = "#667781";
const LINE = "#e9edef";
const NOTE = "Stock changes daily. Please confirm before ordering.";

// groups: [{ fabric, uom, rows: [{ colour, hex, available }] }]
export function stockImage(title, groups) {
	const rows = groups.reduce((count, group) => count + group.rows.length, 0);
	const height = PAD + 72 + groups.length * 64 + rows * ROW + 56 + PAD;
	const canvas = document.createElement("canvas");
	canvas.width = WIDTH;
	canvas.height = height;
	const ctx = canvas.getContext("2d");
	ctx.fillStyle = "#ffffff";
	ctx.fillRect(0, 0, WIDTH, height);
	ctx.textBaseline = "middle";

	let y = PAD + 20;
	text(ctx, title, PAD, y, `700 30px ${FONT}`, INK);
	y += 52;
	for (const group of groups) {
		y += 32;
		text(ctx, `${group.fabric} (${group.uom})`, PAD, y, `700 24px ${FONT}`, INK);
		y += 32;
		for (const row of group.rows) {
			rule(ctx, y);
			drawRow(ctx, row, y + ROW / 2);
			y += ROW;
		}
	}
	rule(ctx, y);
	text(ctx, NOTE, PAD, y + 36, `400 20px ${FONT}`, MUTED);
	return new Promise((resolve, reject) =>
		canvas.toBlob(
			(blob) => (blob ? resolve(blob) : reject(new Error("no image"))),
			"image/png"
		)
	);
}

function drawRow(ctx, row, y) {
	ctx.beginPath();
	ctx.arc(PAD + 14, y, 14, 0, Math.PI * 2);
	ctx.fillStyle = row.hex || "#d1d7db";
	ctx.fill();
	ctx.strokeStyle = "#c4cbd0";
	ctx.lineWidth = 1;
	ctx.stroke();
	const amount = customerQuantity(row.available);
	const out = !(Number(row.available) > 0);
	ctx.font = `600 22px ${FONT}`;
	const amountWidth = ctx.measureText(amount).width;
	text(ctx, amount, WIDTH - PAD - amountWidth, y, `600 22px ${FONT}`, out ? "#b42318" : INK);
	const room = WIDTH - PAD * 2 - 44 - amountWidth - 16;
	text(ctx, fitted(ctx, row.colour || "No colour", room, `400 22px ${FONT}`), PAD + 44, y);
}

function text(ctx, words, x, y, font, colour) {
	if (font) ctx.font = font;
	if (colour) ctx.fillStyle = colour;
	else ctx.fillStyle = INK;
	ctx.fillText(words, x, y);
}

function rule(ctx, y) {
	ctx.fillStyle = LINE;
	ctx.fillRect(PAD, y, WIDTH - PAD * 2, 1);
}

// a long colour name ends in "…", so it never runs into the quantity
function fitted(ctx, words, room, font) {
	ctx.font = font;
	if (ctx.measureText(words).width <= room) return words;
	let cut = words;
	while (cut.length > 1 && ctx.measureText(`${cut}…`).width > room) cut = cut.slice(0, -1);
	return `${cut}…`;
}
