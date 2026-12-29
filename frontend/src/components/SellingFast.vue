<template>
	<!-- what sells this week, with its stock: something to offer on the next call -->
	<section class="flex flex-col gap-2.5" aria-labelledby="selling-fast">
		<div class="flex items-baseline gap-2">
			<h2 id="selling-fast" class="min-w-0 flex-1 text-base font-semibold text-ink-gray-9">
				Selling fast · ready to pitch
			</h2>
			<router-link
				:to="{ name: 'Stock' }"
				class="tap shrink-0 text-sm font-semibold text-brand-ink hover:underline"
				>Stock</router-link
			>
		</div>
		<ul
			v-if="rows.length"
			class="no-scrollbar -mx-4 flex snap-x scroll-px-4 gap-2.5 overflow-x-auto px-4 pb-1 lg:mx-0 lg:scroll-px-0 lg:px-0"
			aria-label="Most ordered items this week"
		>
			<li
				v-for="row in rows"
				:key="row.item_code"
				class="panel flex w-40 shrink-0 snap-start flex-col overflow-hidden"
			>
				<button
					type="button"
					class="flex flex-1 flex-col text-left"
					:aria-label="`${nameOf(row)}: see stock`"
					@click="emit('open', row.item_code)"
				>
					<span class="block aspect-[4/3] w-full bg-surface-gray-2">
						<img
							v-if="row.image && !broken.has(row.item_code)"
							:src="row.image"
							alt=""
							class="size-full object-cover"
							loading="lazy"
							@error="broken.add(row.item_code)"
						/>
						<span v-else class="grid size-full place-items-center text-ink-gray-4">
							<LucidePackage class="size-7" />
						</span>
					</span>
					<span class="flex flex-col gap-0.5 px-3 pt-2.5">
						<span class="truncate text-sm font-semibold text-ink-gray-9">{{
							nameOf(row)
						}}</span>
						<span
							v-if="row.available !== undefined"
							class="truncate text-sm tabular-nums"
							:class="row.available > 0 ? 'text-ink-green-7' : 'text-ink-gray-5'"
							>{{
								row.available > 0
									? `${quantity(row.available, row.stock_uom)} available`
									: "Out of stock"
							}}</span
						>
					</span>
				</button>
				<div class="p-3 pt-2">
					<button
						type="button"
						class="tap flex h-9 w-full items-center justify-center gap-1.5 rounded-pill border border-outline-gray-2 text-sm font-medium text-ink-gray-8 hover:bg-surface-gray-2"
						:aria-label="`Share ${nameOf(row)}`"
						@click="share(row)"
					>
						<LucideShare2 class="size-4" /> Share
					</button>
				</div>
			</li>
		</ul>
		<p v-else class="flex items-center gap-3 text-base text-ink-gray-6">
			<LucidePackage class="size-5 text-ink-gray-5" />
			No orders in the last {{ days }} days yet.
		</p>
	</section>
</template>

<script setup>
import { reactive } from "vue";
import { quantity } from "@/utils/format";
import { toast } from "@/utils/toast";

defineProps({ rows: { type: Array, required: true }, days: { type: Number, default: 7 } });
const emit = defineEmits(["open"]);
const broken = reactive(new Set());

function nameOf(row) {
	return row.commercial_name || row.item_name || row.item_code;
}

// to a customer on WhatsApp or anywhere: the item, its colour and dia, and what can be sold now
async function share(row) {
	const details = [row.color, row.width && `Dia ${row.width}`].filter(Boolean).join(" · ");
	const lines = [
		nameOf(row),
		details,
		row.available > 0 && `${quantity(row.available, row.stock_uom)} available`,
	];
	const text = lines.filter(Boolean).join("\n");
	if (navigator.share) {
		try {
			await navigator.share({ title: nameOf(row), text });
		} catch {
			// the user closed the share sheet
		}
		return;
	}
	try {
		await navigator.clipboard.writeText(text);
		toast.success("Copied. Paste it into a chat.");
	} catch {
		toast.error("Sharing isn't available on this device.");
	}
}
</script>
