<template>
	<section class="panel flex flex-col gap-3 p-4" :aria-label="title">
		<header class="flex items-start gap-3">
			<ColourDot :hex="answer.hex" class="mt-0.5" />
			<h2
				class="min-w-0 flex-1 break-words text-base font-semibold leading-snug text-ink-gray-9"
			>
				{{ title }}
			</h2>
			<span
				class="shrink-0 rounded-full px-2.5 py-0.5 text-xs font-semibold"
				:class="madeToOrder ? TONES.Short : TONES[answer.verdict] || TONES['In stock']"
				>{{ madeToOrder ? "Made to order" : verdictText }}</span
			>
		</header>

		<div
			class="flex items-baseline justify-between gap-3 rounded-field bg-surface-blue-1 px-3 py-2.5"
		>
			<span class="flex flex-col">
				<span class="text-base text-ink-gray-9">Available</span>
				<span class="text-xs tabular-nums text-ink-gray-6"
					>stock {{ quantity(answer.in_stock) }}</span
				>
			</span>
			<span class="flex items-baseline gap-3">
				<span v-if="answer.asked" class="text-sm tabular-nums text-ink-gray-6"
					>asked {{ quantity(answer.asked) }}</span
				>
				<span class="text-2xl font-bold tabular-nums" :class="figure"
					>{{ quantity(answer.available) }}
					<span class="text-base font-semibold">{{ answer.uom }}</span></span
				>
			</span>
		</div>

		<!-- each dia is its own item: the one picked goes to the quotation -->
		<div v-if="answer.dias.length > 1" class="flex flex-col gap-1.5">
			<p class="text-xs font-medium text-ink-gray-6">By dia · tap one for the quotation</p>
			<div class="flex flex-wrap gap-1.5">
				<button
					v-for="dia in answer.dias"
					:key="dia.name"
					type="button"
					class="flex min-h-9 items-center gap-1.5 rounded-full px-3 text-sm tabular-nums transition-colors"
					:class="
						dia.name === picked
							? 'bg-brand-soft font-medium text-brand-ink'
							: 'bg-surface-gray-2 text-ink-gray-8 hover:bg-surface-gray-3'
					"
					:aria-pressed="dia.name === picked"
					@click="picked = dia.name"
				>
					{{ dia.width || "No dia" }}
					<span class="font-semibold">{{ quantity(dia.available) }}</span>
				</button>
			</div>
		</div>
		<p v-else-if="answer.dias[0]?.width" class="text-sm text-ink-gray-6">
			Dia {{ answer.dias[0].width }}
		</p>

		<p
			v-if="madeToOrder"
			class="flex items-start gap-2 rounded-field bg-surface-amber-2 px-3 py-2 text-sm text-ink-amber-8"
		>
			<LucideTriangleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
			{{ quantity(answer.asked, answer.uom) }} is {{ MTO_FROM_KG }} kg or more, so it is made
			to order, not ready stock. The delivery date comes from the sales head.
		</p>

		<p class="text-xs text-ink-gray-5">Live from ERPNext · updated {{ answer.at }}</p>

		<!-- a bulk order goes to the sales head first; the other actions stay below it -->
		<button
			v-if="actions && madeToOrder"
			type="button"
			class="tap flex min-h-12 items-center justify-center gap-2 rounded-field bg-brand px-3 text-base font-medium text-white hover:opacity-90"
			@click="emit('mto')"
		>
			<LucideFactory class="size-5" aria-hidden="true" /> MTO request
		</button>

		<!-- one row of three: an icon over a short name, so every name shows on a narrow phone -->
		<div v-if="actions" class="flex gap-2">
			<button
				v-if="boot.can_create?.Quotation"
				type="button"
				class="tap flex min-h-14 min-w-0 flex-1 flex-col items-center justify-center gap-1 rounded-field px-1 text-xs font-medium hover:opacity-90"
				:class="madeToOrder ? 'bg-surface-gray-2 text-ink-gray-8' : 'bg-brand text-white'"
				aria-label="Add to quotation"
				@click="emit('quote', picked)"
			>
				<LucideFilePlus class="size-5" aria-hidden="true" /> Quotation
			</button>
			<button
				v-if="boot.has_inbox"
				type="button"
				class="tap flex min-h-14 min-w-0 flex-1 flex-col items-center justify-center gap-1 rounded-field px-1 text-xs font-medium bg-surface-gray-2 text-ink-gray-8 hover:bg-surface-gray-3"
				aria-label="Draft a WhatsApp reply"
				@click="emit('reply')"
			>
				<LucideMessageCircle class="size-5" aria-hidden="true" /> WhatsApp
			</button>
			<button
				type="button"
				class="tap flex min-h-14 min-w-0 flex-1 flex-col items-center justify-center gap-1 rounded-field px-1 text-xs font-medium bg-surface-gray-2 text-ink-gray-8 hover:bg-surface-gray-3"
				aria-label="Show alternatives"
				@click="emit('alternatives')"
			>
				<LucidePalette class="size-5" aria-hidden="true" /> Alternatives
			</button>
		</div>
	</section>
</template>

<script setup>
// One answer of Ask AI: a fabric and colour, what is available against what was asked, its dias, and
// what to do next. The numbers are ERPNext's; Jarvis only named the fabric and colour.
import { computed, ref } from "vue";
import { boot } from "@/boot";
import ColourDot from "@/components/ColourDot.vue";
import { quantity } from "@/utils/format";
import { MTO_FROM_KG, isMadeToOrder } from "@/utils/stockRequest";

const props = defineProps({
	answer: { type: Object, required: true },
	// the last answer carries the buttons
	actions: { type: Boolean, default: false },
});
const emit = defineEmits(["reply", "quote", "alternatives", "mto"]);

// 300 kg and above is made to order: it is never promised from ready stock
const madeToOrder = computed(() => isMadeToOrder(props.answer.asked, props.answer.uom));

// the dia with the most to sell leads the list and starts picked
const picked = ref(props.answer.dias[0]?.name || null);
const title = computed(() => `${props.answer.fabric} · ${props.answer.colour || "No colour"}`);
const verdictText = computed(() =>
	props.answer.verdict === "Short"
		? `Short by ${quantity(props.answer.short_by, props.answer.uom)}`
		: props.answer.verdict
);
const figure = computed(() =>
	props.answer.available > 0 ? "text-ink-blue-8" : "text-ink-gray-5"
);
const TONES = {
	"Can supply": "bg-surface-green-2 text-ink-green-8",
	"In stock": "bg-surface-green-2 text-ink-green-8",
	"Low stock": "bg-surface-amber-2 text-ink-amber-8",
	Short: "bg-surface-amber-2 text-ink-amber-8",
	"Out of stock": "bg-surface-red-2 text-ink-red-8",
};
</script>
