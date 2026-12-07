<template>
	<!-- AI replies above the reply box: written only when asked, tapped into the box to edit -->
	<div v-if="boot.has_ai" class="flex flex-col items-start gap-1.5" :class="look.wrap">
		<template v-if="replies.length">
			<button
				v-for="reply in replies"
				:key="reply"
				type="button"
				class="flex max-w-full items-start gap-2 rounded-2xl px-3 py-2 text-left text-sm"
				:class="look.reply"
				@click="pick(reply)"
			>
				<LucideSparkles class="mt-0.5 size-4 shrink-0" :class="look.icon" />
				<span class="line-clamp-3 min-w-0">{{ reply }}</span>
			</button>
			<button
				type="button"
				class="px-1 text-xs font-medium"
				:class="look.quiet"
				@click="replies = []"
			>
				Hide suggestions
			</button>
		</template>
		<!-- while the AI writes: what it is doing, over chips the shape of the replies to come -->
		<div
			v-else-if="loading"
			class="flex w-full flex-col items-start gap-1.5"
			role="status"
			aria-live="polite"
		>
			<p class="flex items-center gap-1.5 px-1 text-[13px] font-medium" :class="look.quiet">
				<LucideSparkles class="thinking-star size-4" :class="look.icon" />
				<Transition name="step" mode="out-in">
					<span :key="step">{{ STEPS[step] }}</span>
				</Transition>
				<span class="thinking-dots" aria-hidden="true"><i /><i /><i /></span>
			</p>
			<div
				v-for="(widths, i) in SKELETONS"
				:key="i"
				class="flex w-full max-w-[22rem] items-start gap-2 rounded-2xl px-3 py-2.5"
				:class="look.skeleton"
				aria-hidden="true"
			>
				<span class="mt-0.5 size-4 shrink-0 rounded-full" :class="look.bar" />
				<span class="flex min-w-0 flex-1 flex-col gap-1.5">
					<span
						v-for="(width, j) in widths"
						:key="j"
						class="shimmer h-3 rounded-full"
						:class="look.bar"
						:style="{ width, animationDelay: `${i * 0.15}s` }"
					/>
				</span>
			</div>
		</div>
		<button
			v-else
			type="button"
			class="flex h-8 items-center gap-1.5 rounded-full px-3 text-sm font-medium"
			:class="look.ask"
			@click="ask"
		>
			<LucideSparkles class="size-4" :class="look.icon" />
			Suggest replies
		</button>
		<p v-if="error" class="px-1 text-sm text-ink-red-6" role="alert">{{ error }}</p>
	</div>
</template>

<script setup>
// AI reply suggestions for a WhatsApp chat or an email thread (sales_one/suggest.py). Each tap is a
// paid AI call, so they are written only when the user asks; picking one fills the reply box.
import { onBeforeUnmount, ref } from "vue";
import { boot } from "@/boot";
import { errorText, post } from "@/utils/api";

const props = defineProps({
	// "chat" (a Periskope Chat name) or "mail" (an email thread)
	kind: { type: String, required: true },
	name: { type: String, required: true },
});
const emit = defineEmits(["pick"]);

// what the AI is doing, in order, while it writes; the last line stays until the replies come
const STEPS = ["Reading the conversation", "Checking prices and stock", "Writing replies"];
const SKELETONS = [
	["92%", "64%"],
	["78%", "48%"],
	["86%", "56%"],
];
const STEP_MS = 1600;

const replies = ref([]);
const step = ref(0);
let stepper = null;
const loading = ref(false);
const error = ref("");

// a chat's chips float over its wallpaper in WhatsApp's colours; an email's are in email's blue
const LOOKS = {
	chat: {
		wrap: "px-1 pb-1.5",
		reply: "bg-wa-panel text-wa-text shadow-[0_1px_0.5px_rgb(11_20_26/0.13)] hover:bg-wa-chip",
		skeleton: "bg-wa-panel shadow-[0_1px_0.5px_rgb(11_20_26/0.13)]",
		bar: "bg-wa-chip",
		ask: "bg-wa-panel text-wa-text shadow-[0_1px_0.5px_rgb(11_20_26/0.13)]",
		icon: "text-wa-green",
		quiet: "text-wa-muted",
	},
	mail: {
		wrap: "px-1 pb-1.5",
		reply: "border border-gm-divider bg-gm-surface text-gm-text hover:bg-gm-hover",
		skeleton: "border border-gm-divider bg-gm-surface",
		bar: "bg-gm-search",
		ask: "bg-gm-blue-soft text-gm-blue-ink",
		icon: "text-gm-blue",
		quiet: "text-gm-muted",
	},
};
const look = LOOKS[props.kind];

async function ask() {
	loading.value = true;
	error.value = "";
	step.value = 0;
	stepper = setInterval(() => {
		if (step.value < STEPS.length - 1) step.value += 1;
	}, STEP_MS);
	try {
		const key = props.kind === "chat" ? "chat" : "thread";
		replies.value = await post(`sales_one.api.${props.kind}.suggest_replies`, {
			[key]: props.name,
		});
	} catch (e) {
		error.value = errorText(e, "Suggestions didn't load. Please try again.");
	} finally {
		clearInterval(stepper);
		loading.value = false;
	}
}

onBeforeUnmount(() => clearInterval(stepper));

function pick(reply) {
	replies.value = [];
	emit("pick", reply);
}
</script>

<style scoped>
/* a light band sweeps across each skeleton line, as the AI "writes" */
.shimmer {
	position: relative;
	overflow: hidden;
}
.shimmer::after {
	content: "";
	position: absolute;
	inset: 0;
	transform: translateX(-100%);
	background: linear-gradient(90deg, transparent, rgb(255 255 255 / 0.55), transparent);
	animation: sweep 1.4s ease-in-out infinite;
	animation-delay: inherit;
}
@media (prefers-color-scheme: dark) {
	.shimmer::after {
		background: linear-gradient(90deg, transparent, rgb(255 255 255 / 0.08), transparent);
	}
}
@keyframes sweep {
	to {
		transform: translateX(100%);
	}
}

/* the star breathes and the dots bounce while it thinks */
.thinking-star {
	animation: breathe 1.6s ease-in-out infinite;
}
@keyframes breathe {
	50% {
		transform: scale(1.2) rotate(12deg);
		opacity: 0.6;
	}
}
.thinking-dots {
	display: inline-flex;
	gap: 2px;
}
.thinking-dots i {
	width: 3px;
	height: 3px;
	border-radius: 9999px;
	background: currentColor;
	animation: bounce 1.2s ease-in-out infinite;
}
.thinking-dots i:nth-child(2) {
	animation-delay: 0.15s;
}
.thinking-dots i:nth-child(3) {
	animation-delay: 0.3s;
}
@keyframes bounce {
	0%,
	60%,
	100% {
		transform: translateY(0);
		opacity: 0.4;
	}
	30% {
		transform: translateY(-3px);
		opacity: 1;
	}
}

.step-enter-active,
.step-leave-active {
	transition: opacity 0.2s, transform 0.2s;
}
.step-enter-from {
	opacity: 0;
	transform: translateY(4px);
}
.step-leave-to {
	opacity: 0;
	transform: translateY(-4px);
}

@media (prefers-reduced-motion: reduce) {
	.shimmer::after,
	.thinking-star,
	.thinking-dots i {
		animation: none;
	}
}
</style>
