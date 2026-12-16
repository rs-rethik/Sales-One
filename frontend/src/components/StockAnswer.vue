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
				:class="TONES[answer.verdict] || TONES['In stock']"
				>{{ verdictText }}</span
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

		<p class="text-xs text-ink-gray-5">Live from ERPNext · updated {{ answer.at }}</p>

		<div v-if="actions" class="flex flex-col gap-2">
			<div class="grid grid-cols-2 gap-2">
				<Button v-if="boot.has_inbox" size="lg" class="btn-round" @click="emit('reply')">
					WhatsApp reply
				</Button>
				<Button
					v-if="boot.can_create?.Quotation"
					variant="solid"
					size="lg"
					class="btn-round"
					@click="emit('quote', picked)"
				>
					Add to quotation
				</Button>
			</div>
			<button
				type="button"
				class="tap self-start rounded-full bg-surface-gray-2 px-3.5 py-2 text-sm font-medium text-ink-gray-8 hover:bg-surface-gray-3"
				@click="emit('alternatives')"
			>
				Show alternatives
			</button>
		</div>
	</section>
</template>

<script setup>
// One answer of Ask AI: a fabric and colour, what is available against what was asked, its dias, and
// what to do next. The numbers are ERPNext's; the AI only read the question.
import { Button } from "frappe-ui";
import { computed, ref } from "vue";
import { boot } from "@/boot";
import ColourDot from "@/components/ColourDot.vue";
import { quantity } from "@/utils/format";

const props = defineProps({
	answer: { type: Object, required: true },
	// the last answer carries the buttons
	actions: { type: Boolean, default: false },
});
const emit = defineEmits(["reply", "quote", "alternatives"]);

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
