<template>
	<section class="panel flex flex-col gap-3 p-4">
		<div class="flex items-start justify-between gap-3">
			<div class="flex min-w-0 flex-col items-start gap-0.5">
				<h3 class="truncate text-lg font-semibold text-ink-gray-9">{{ line.fabric }}</h3>
				<p class="text-sm text-ink-gray-6">
					Colour: <strong class="text-ink-gray-8">{{ line.colour || "None" }}</strong>
					<template v-if="line.width"> · Dia {{ line.width }}</template>
				</p>
				<span
					class="mt-1 rounded-full px-2 py-px text-xs font-semibold tabular-nums"
					:class="badge.tone"
					>{{ badge.text }}</span
				>
			</div>
			<div class="flex shrink-0 items-center gap-1">
				<button
					type="button"
					class="tap grid size-8 place-items-center rounded-full text-ink-gray-6 hover:bg-surface-gray-2 active:bg-surface-gray-3"
					:aria-label="`Remove ${line.fabric} ${line.colour} from the deal`"
					@click="emit('remove')"
				>
					<LucideTrash2 class="size-4" />
				</button>
			</div>
		</div>

		<div class="flex gap-2">
			<template v-if="isWeight(line.uom)">
				<button
					v-for="chipQty in QTY_CHIPS.slice(0, 3)"
					:key="chipQty"
					type="button"
					class="tap min-h-11 flex-1 rounded-full border text-base font-medium tabular-nums"
					:class="
						line.qty === chipQty
							? 'border-brand bg-surface-green-1 text-ink-green-8'
							: 'border-outline-gray-2 bg-surface-base text-ink-gray-7'
					"
					@click="set({ qty: chipQty })"
				>
					{{ chipQty }}
				</button>
			</template>
			<label class="relative min-w-24 flex-[1.4]">
				<span class="sr-only">Quantity of {{ line.fabric }} {{ line.colour }}</span>
				<input
					:value="line.qty || ''"
					type="number"
					min="0"
					inputmode="decimal"
					class="field !pr-10 text-lg font-semibold tabular-nums"
					placeholder="0"
					@input="set({ qty: Number($event.target.value) || 0 })"
				/>
				<span
					class="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-sm font-semibold text-ink-gray-6"
					>{{ unitLabel(line.uom) }}</span
				>
			</label>
		</div>
		<SupplyNote v-if="line.qty > 0" :line="line" />

		<div
			class="flex items-end justify-between gap-3 border-t border-dashed border-outline-gray-2 pt-3"
		>
			<div class="flex min-w-0 flex-col gap-1">
				<label class="relative w-36">
					<span class="sr-only">Rate of {{ line.fabric }} {{ line.colour }}</span>
					<span
						class="pointer-events-none absolute left-3 top-1/2 -translate-y-1/2 text-base font-semibold text-ink-gray-7"
						>₹</span
					>
					<input
						:value="line.rate ?? ''"
						type="number"
						min="0"
						inputmode="decimal"
						class="field !pl-7 !pr-11 text-lg font-semibold tabular-nums"
						:class="line.rate == null && 'border-outline-amber-3'"
						placeholder="Rate"
						@input="
							set({
								rate:
									$event.target.value === ''
										? null
										: Number($event.target.value),
							})
						"
					/>
					<span
						class="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-sm text-ink-gray-6"
						>/{{ unitLabel(line.uom) }}</span
					>
				</label>
				<span class="text-sm text-ink-gray-6">{{ hint }}</span>
			</div>
			<span class="shrink-0 text-lg font-bold tabular-nums text-ink-gray-9">{{
				rupees(lineAmount(line))
			}}</span>
		</div>
	</section>
</template>

<script setup>
import { computed } from "vue";
import SupplyNote from "@/components/SupplyNote.vue";
import { quantity, rupees } from "@/utils/format";
import { QTY_CHIPS, isWeight, lineAmount, shortDate, supply, unitLabel } from "@/utils/quickDeal";

// One deal line on the form: a fabric in one colour (and dia), its quantity and the typed rate.
const props = defineProps({ line: { type: Object, required: true } });
const emit = defineEmits(["update", "remove"]);

const set = (change) => emit("update", { ...props.line, ...change });

const badge = computed(() => {
	const { kind, available } = supply(props.line);
	const amount = quantity(available, unitLabel(props.line.uom));
	if (kind === "mto") return { text: "MTO", tone: "bg-surface-blue-2 text-ink-blue-8" };
	if (!(available > 0)) return { text: "Out of stock", tone: "bg-surface-red-2 text-ink-red-8" };
	if (kind === "short")
		return { text: `Only ${amount}`, tone: "bg-surface-amber-2 text-ink-amber-8" };
	return { text: `In stock · ${amount}`, tone: "bg-surface-green-2 text-ink-green-8" };
});
const hint = computed(() => {
	const billed = props.line.last_billed;
	if (props.line.rate == null) return "Type the rate";
	if (billed) return `Last billed ${rupees(billed.rate)} · ${shortDate(billed.date)}`;
	return "Typed by you";
});
</script>
