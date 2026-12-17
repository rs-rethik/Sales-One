<template>
	<section
		class="flex flex-col gap-2 rounded-card border border-outline-red-2 bg-surface-base p-4"
		:aria-label="`${card.fabric} ${colour} is out of stock`"
	>
		<header class="flex items-start gap-3">
			<ColourDot :hex="row.hex" class="mt-0.5" />
			<h2
				class="min-w-0 flex-1 break-words text-lg font-semibold leading-snug text-ink-gray-9"
			>
				{{ card.fabric }} · {{ colour }}
			</h2>
			<StockStatus status="Out" />
		</header>
		<p class="text-3xl font-bold tabular-nums text-ink-red-7">0 {{ card.uom }}</p>
		<p v-if="row.in_stock > 0" class="text-sm text-ink-gray-6">
			{{ quantity(row.in_stock, card.uom) }} in stock, all of it held for orders.
		</p>
		<!-- the demand is worth keeping even when there is nothing to sell -->
		<Button
			variant="solid"
			size="lg"
			class="btn-round mt-1"
			@click="emit('action', 'enquiry', row)"
		>
			Log enquiry
		</Button>
		<!-- told once in the bell when Available goes above 0; a second tap stops it -->
		<Button
			size="lg"
			class="btn-round"
			:loading="saving"
			:aria-pressed="watching"
			@click="toggleAlert"
		>
			<template #prefix>
				<LucideBellRing
					v-if="watching"
					class="size-4 text-ink-green-7"
					aria-hidden="true"
				/>
				<LucideBell v-else class="size-4" aria-hidden="true" />
			</template>
			{{ watching ? "Notifying you ✓" : "Notify me when back in stock" }}
		</Button>
		<Button size="lg" class="btn-round" @click="emit('open')">
			See its dias and batches
		</Button>
	</section>

	<section v-if="rows.length" class="panel flex flex-col overflow-hidden">
		<header class="flex items-baseline justify-between gap-3 px-4 py-3">
			<h2 class="text-base font-semibold text-ink-gray-9">In stock now</h2>
			<span class="shrink-0 text-xs text-ink-gray-6">{{ card.fabric }}, other colours</span>
		</header>
		<div class="flex flex-col border-t border-outline-gray-1">
			<StockRow
				v-for="other in rows"
				:key="other.colour"
				:row="other"
				:starred="isStarred(card.fabric, other.colour)"
				:ticked="stockList.ticking ? inStockList(card.fabric, other.colour) : null"
				@tick="emit('tick', other)"
				@open="emit('open', other)"
				@action="(kind) => emit('action', kind, other)"
			/>
		</div>
	</section>
	<p
		v-else-if="loaded"
		class="rounded-card bg-surface-gray-1 px-4 py-3.5 text-base text-ink-gray-7"
	>
		No other colour of {{ card.fabric }} has stock to sell.
	</p>
</template>

<script setup>
// The search found one colour and it has nothing to sell: say so in large, and show the colours of
// the same fabric that are in stock now.
import { Button } from "frappe-ui";
import { computed, ref, watch } from "vue";
import ColourDot from "@/components/ColourDot.vue";
import StockRow from "@/components/StockRow.vue";
import StockStatus from "@/components/StockStatus.vue";
import { errorText, get, post } from "@/utils/api";
import { quantity } from "@/utils/format";
import { inStockList, stockList } from "@/utils/stockList";
import { isStarred } from "@/utils/stockStars";
import { toast } from "@/utils/toast";

const props = defineProps({ card: { type: Object, required: true } });
const emit = defineEmits(["open", "action", "tick"]);
const row = computed(() => props.card.rows[0]);
const colour = computed(() => row.value.colour || "No colour");
const rows = ref([]);
const loaded = ref(false);
const watching = ref(false);
const saving = ref(false);

watch(
	() => [props.card.fabric, row.value.colour, props.card.uom],
	async ([fabric, name, uom]) => {
		rows.value = [];
		loaded.value = false;
		watching.value = false;
		get("sales_one.api.stock.get_stock_alert", { fabric, colour: name })
			.then((on) => (watching.value = Boolean(on)))
			.catch(() => {});
		try {
			const result = await get("sales_one.api.stock.get_stock_alternatives", {
				fabric,
				colour: name,
				uom,
			});
			rows.value = result.rows;
			loaded.value = true;
		} catch {
			// the card above still answers the question; the other colours are a search away
		}
	},
	{ immediate: true }
);

async function toggleAlert() {
	saving.value = true;
	try {
		watching.value = Boolean(
			await post("sales_one.api.stock.set_stock_alert", {
				fabric: props.card.fabric,
				colour: row.value.colour,
				on: !watching.value,
			})
		);
		toast.success(
			watching.value ? "We'll tell you when it's back" : "Stopped. You won't be told"
		);
	} catch (e) {
		toast.error(errorText(e, "That didn't save. Try again."));
	} finally {
		saving.value = false;
	}
}
</script>
