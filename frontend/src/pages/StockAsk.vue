<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<PageBody
			title="Ask AI"
			subtitle="Answered by Jarvis from ERPNext"
			back="Stock"
			:back-to="{ name: 'Stock' }"
			width="md"
		>
			<p
				v-if="!state.turns.length"
				class="rounded-card bg-surface-gray-1 px-4 py-3.5 text-base text-ink-gray-7"
			>
				Say or type what the customer needs, such as “mars navy 500 kg”. Jarvis reads it
				from ERPNext. Then ask on: “what about rama blue?”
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
				<!-- Jarvis's reply, growing as it is written -->
				<div
					v-else-if="turn.kind === 'jarvis'"
					class="flex max-w-[92%] flex-col gap-1 self-start rounded-card rounded-bl-sm bg-surface-white px-4 py-2.5 shadow-sm"
					:aria-busy="!turn.done"
				>
					<span class="flex items-center gap-1.5 text-xs font-medium text-ink-gray-6">
						<LucideSparkles class="size-3.5 text-brand" aria-hidden="true" /> Jarvis
					</span>
					<p
						v-if="turn.text"
						class="whitespace-pre-line break-words text-base text-ink-gray-9"
					>
						{{ turn.text }}
					</p>
					<p v-if="!turn.done" class="animate-pulse text-sm text-ink-gray-6">
						{{ turn.status }}
					</p>
				</div>
				<StockAnswer
					v-else-if="turn.kind === 'answer'"
					:answer="turn"
					:actions="index === lastAnswer"
					@reply="draftReply(turn)"
					@quote="(item) => addToQuotation(turn, item)"
					@alternatives="showAlternatives(turn)"
					@mto="requestMto(turn)"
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
					:disabled="!text.trim() || state.busy"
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
import { newChat } from "@/utils/jarvisChat";

// The conversation stays while the Sales Person looks at another page and comes back.
const state = newChat();
</script>

<script setup>
// Ask AI on Stock: a question, typed or spoken, goes to Jarvis. Its reply shows as it is written
// (Jarvis's socket event), then the stock card for the fabric it names. Jarvis keeps the chat, so
// the next question can lean on the one before ("what about rama blue?").
import dayjs from "dayjs";
import { Button } from "frappe-ui";
import { computed, ref, watch } from "vue";
import { useRouter } from "vue-router";
import PageBody from "@/components/PageBody.vue";
import StockAnswer from "@/components/StockAnswer.vue";
import StockRow from "@/components/StockRow.vue";
import { openCompose } from "@/ui";
import { errorText, get, post } from "@/utils/api";
import { useJarvisChat } from "@/utils/jarvisChat";
import { customerReply, requestRoute } from "@/utils/stockRequest";
import { canListen, useVoice } from "@/utils/voice";

const router = useRouter();
const text = ref("");
let spoken = false;

const lastAnswer = computed(() => state.turns.findLastIndex((turn) => turn.kind === "answer"));

const {
	end,
	add,
	send: sendToJarvis,
} = useJarvisChat(state, {
	ask: (question) =>
		post("sales_one.api.stock.ask_stock", {
			question,
			conversation: state.conversation || undefined,
		}),
	read: (message) =>
		get("sales_one.api.stock.get_stock_answer", { conversation: state.conversation, message }),
	// the card comes with the reply once Jarvis has finished
	async finish(reply, turn) {
		if (!turn.text && !reply.card) turn.text = "Jarvis gave no answer. Try asking again.";
		if (reply.card) await add({ kind: "answer", ...reply.card, at: dayjs().format("h:mm A") });
	},
});

async function send(words = text.value) {
	const question = words.trim();
	if (!question || state.busy) return;
	text.value = "";
	const voice = spoken;
	spoken = false;
	await sendToJarvis(question, { voice });
}

async function showAlternatives(answer) {
	if (state.busy) return;
	state.busy = true;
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
		state.busy = false;
	}
}

// a first message from the card's own numbers; the Sales Person edits it before it is sent
function draftReply(answer) {
	openCompose("whatsapp", { text: customerReply(answer) });
}

function requestMto(answer) {
	router.push(requestRoute("mto", answer, answer.asked));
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
