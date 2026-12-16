<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<PageBody
			title="Ask AI"
			subtitle="Ask about any fabric or colour"
			back="Stock"
			:back-to="{ name: 'Stock' }"
			width="md"
		>
			<p
				v-if="!state.turns.length"
				class="rounded-card bg-surface-gray-1 px-4 py-3.5 text-base text-ink-gray-7"
			>
				Say or type what the customer needs, such as “mars navy 500 kg”. Then ask on: “what
				about rama blue?”
			</p>

			<template v-for="(turn, index) in state.turns" :key="index">
				<!-- the question, on the right like a sent message -->
				<p
					v-if="turn.kind === 'question'"
					class="max-w-[85%] self-end rounded-card rounded-br-sm bg-surface-gray-2 px-4 py-2.5 text-base text-ink-gray-9"
				>
					<span
						v-if="turn.voice"
						class="flex items-center gap-1.5 text-xs text-ink-gray-6"
					>
						<LucideMic class="size-3.5 text-brand" aria-hidden="true" /> Voice
					</span>
					{{ turn.text }}
				</p>
				<StockAnswer
					v-else-if="turn.kind === 'answer'"
					:answer="turn"
					:actions="index === lastAnswer"
					@reply="draftReply(turn)"
					@quote="(item) => addToQuotation(turn, item)"
					@alternatives="showAlternatives(turn)"
				/>
				<section
					v-else-if="turn.kind === 'alternatives'"
					class="panel flex flex-col overflow-hidden"
				>
					<h2 class="px-4 py-3 text-base font-semibold text-ink-gray-9">
						{{ turn.fabric }}
						<span class="font-normal text-ink-gray-6">· other colours in stock</span>
					</h2>
					<div
						v-if="turn.rows.length"
						class="flex flex-col border-t border-outline-gray-1"
					>
						<StockRow
							v-for="row in turn.rows"
							:key="row.colour"
							:row="row"
							@click="send(`${turn.fabric} ${row.colour}`)"
						/>
					</div>
					<p
						v-else
						class="border-t border-outline-gray-1 px-4 py-3 text-base text-ink-gray-6"
					>
						No other colour of this fabric has stock.
					</p>
				</section>
				<p
					v-else
					class="rounded-card bg-surface-gray-1 px-4 py-3 text-base text-ink-gray-8"
					:role="turn.kind === 'error' ? 'alert' : undefined"
				>
					{{ turn.text }}
				</p>
			</template>

			<div
				v-if="busy"
				class="panel flex flex-col gap-3 p-4"
				aria-busy="true"
				aria-label="Checking stock"
			>
				<div class="h-5 w-1/2 animate-pulse rounded bg-surface-gray-2" />
				<div class="h-12 animate-pulse rounded-field bg-surface-gray-2" />
			</div>
			<div ref="end" />
		</PageBody>

		<footer class="safe-bottom shrink-0 border-t border-outline-gray-1 bg-surface-base">
			<form class="page-frame flex items-center gap-2 py-3" @submit.prevent="send()">
				<label class="relative flex min-w-0 flex-1 items-center">
					<span class="sr-only">Your question</span>
					<input
						v-model="text"
						type="text"
						enterkeyhint="send"
						autocomplete="off"
						maxlength="300"
						:placeholder="listening ? 'Listening…' : 'Ask about any fabric or colour'"
						class="h-12 w-full rounded-full border border-transparent bg-surface-gray-2 pl-4 text-base text-ink-gray-9 placeholder:text-ink-gray-5 focus:border-outline-gray-4 focus:outline-none focus:ring-0"
						:class="canListen ? 'pr-12' : 'pr-4'"
					/>
					<button
						v-if="canListen"
						type="button"
						class="absolute right-1.5 grid size-9 place-items-center rounded-full"
						:class="
							listening
								? 'bg-surface-red-2 text-ink-red-6'
								: 'text-brand hover:bg-surface-gray-3'
						"
						:aria-label="listening ? 'Stop listening' : 'Ask by voice'"
						:aria-pressed="listening"
						@click="toggleVoice"
					>
						<LucideMic class="size-5" />
					</button>
				</label>
				<Button
					variant="solid"
					size="lg"
					class="btn-round shrink-0"
					type="submit"
					aria-label="Ask"
					:disabled="!text.trim() || busy"
				>
					<template #icon><LucideArrowUp class="size-5" /></template>
				</Button>
			</form>
			<p v-if="voiceError" role="alert" class="page-frame pb-2 text-sm text-ink-gray-7">
				{{ voiceError }}
			</p>
		</footer>
	</div>
</template>

<script>
import { reactive } from "vue";

// The conversation stays while the Sales Person looks at another page and comes back.
const state = reactive({ turns: [] });
</script>

<script setup>
// Ask AI on Stock: a question, typed or spoken, answered with a stock card; the next question keeps
// the fabric and quantity of the one before ("what about rama blue?").
import dayjs from "dayjs";
import { Button } from "frappe-ui";
import { computed, nextTick, ref, watch } from "vue";
import { useRouter } from "vue-router";
import PageBody from "@/components/PageBody.vue";
import StockAnswer from "@/components/StockAnswer.vue";
import StockRow from "@/components/StockRow.vue";
import { openCompose } from "@/ui";
import { errorText, get, post } from "@/utils/api";
import { quantity } from "@/utils/format";
import { canListen, useVoice } from "@/utils/voice";

const router = useRouter();
const text = ref("");
const busy = ref(false);
const end = ref(null);
let spoken = false;

const lastAnswer = computed(() => state.turns.findLastIndex((turn) => turn.kind === "answer"));

async function add(turn) {
	state.turns.push(turn);
	await nextTick();
	end.value?.scrollIntoView({ behavior: "smooth", block: "end" });
}

async function send(words = text.value) {
	const question = words.trim();
	if (!question || busy.value) return;
	// the request behind the last answer: the AI keeps what the new question doesn't change
	const previous = state.turns[lastAnswer.value]?.request;
	text.value = "";
	busy.value = true;
	await add({ kind: "question", text: question, voice: spoken });
	spoken = false;
	try {
		const answer = await post("sales_one.api.stock.ask_stock", {
			question,
			previous: previous ? JSON.stringify(previous) : undefined,
		});
		if (answer.found) await add({ kind: "answer", ...answer, at: dayjs().format("h:mm A") });
		else await add({ kind: "note", text: answer.message });
	} catch (e) {
		await add({ kind: "error", text: errorText(e, "That couldn't be answered. Try again.") });
	} finally {
		busy.value = false;
	}
}

async function showAlternatives(answer) {
	if (busy.value) return;
	busy.value = true;
	try {
		const result = await get("sales_one.api.stock.get_stock_alternatives", {
			fabric: answer.fabric,
			colour: answer.colour,
			uom: answer.uom,
		});
		await add({ kind: "alternatives", ...result });
	} catch (e) {
		await add({ kind: "error", text: errorText(e, "The alternatives couldn't be loaded.") });
	} finally {
		busy.value = false;
	}
}

// a first message from the card's own numbers; the Sales Person edits it before it is sent
function draftReply(answer) {
	const name = `${answer.fabric} in ${answer.colour || "this colour"}`;
	const have = quantity(answer.available, answer.uom);
	const asked = quantity(answer.asked, answer.uom);
	let reply = `${name} is in stock: ${have} available now.`;
	if (answer.verdict === "Out of stock") reply = `${name} is out of stock right now.`;
	else if (answer.verdict === "Can supply")
		reply = `Yes, we can supply ${asked} of ${name} from ready stock.`;
	else if (answer.verdict === "Short")
		reply = `We have ${have} of ${name} in ready stock now, against the ${asked} you asked for.`;
	openCompose("whatsapp", { text: reply });
}

function addToQuotation(answer, item) {
	router.push({
		name: "NewQuotation",
		query: { item, qty: answer.asked || undefined },
	});
}

// a spoken question is asked as soon as the Sales Person stops speaking
const {
	listening,
	error: voiceError,
	toggle,
} = useVoice((words) => {
	text.value = words;
});

function toggleVoice() {
	if (!listening.value) text.value = "";
	toggle();
}

watch(listening, (now, before) => {
	if (before && !now && text.value.trim()) {
		spoken = true;
		send();
	}
});
</script>
