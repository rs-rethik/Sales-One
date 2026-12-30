// A conversation with Jarvis on one of the app's pages (Ask AI on Stock, Reports). Its reply shows as it
// is written, from Jarvis's socket event; the finished one is read from the server.
import { nextTick, onBeforeUnmount, onMounted, reactive, ref } from "vue";
import { onJarvisEvent, startSocket } from "@/socket";
import { errorText } from "@/utils/api";

// the socket can drop on a phone: the saved reply is also read every few seconds
const CHECK_EVERY = 4000;
const GIVE_UP_AFTER = 180000;
// blocks in a reply that are meant for a program, also while one is half written
const BLOCKS = /```(?:stock-request|report-recipe|jarvis-[a-z]+)[\s\S]*?(?:```|$)/g;

// What a page keeps outside its component, so the conversation is still there on coming back: the turns
// shown, the Jarvis chat they are in, and the question Jarvis is still answering.
export const newChat = () =>
	reactive({ turns: [], conversation: null, busy: false, asking: null });

// ask(question) sends it and read(message) reads the reply; finish(reply, turn) shows what came with it.
export function useJarvisChat(state, { ask, read, finish }) {
	const end = ref(null);
	let timer = null;

	async function add(turn) {
		state.turns.push(turn);
		await nextTick();
		end.value?.scrollIntoView({ behavior: "smooth", block: "nearest" });
		return state.turns.at(-1);
	}

	async function send(question, more = {}) {
		state.busy = true;
		await add({ kind: "question", text: question, ...more });
		const turn = await add({
			kind: "jarvis",
			text: "",
			status: "Asking Jarvis…",
			done: false,
		});
		state.asking = { turn, since: Date.now(), run: null, message: null, reading: false };
		const mine = state.asking;
		try {
			const sent = await ask(question);
			if (state.asking !== mine) return;
			if (!sent.ok) return fail(sent.message);
			state.conversation = sent.conversation;
			Object.assign(mine, { run: sent.run, message: sent.message });
			watchReply();
		} catch (e) {
			if (state.asking === mine)
				fail(errorText(e, "Jarvis couldn't be reached. Try again."));
		}
	}

	// One step of Jarvis's reply, from the socket. "text" is the whole reply so far.
	function onEvent(event) {
		const { asking } = state;
		if (!asking?.run || event.conversation_id !== state.conversation) return;
		if (event.run_id && ![asking.run, "recovered"].includes(event.run_id)) return;
		const { turn } = asking;
		if (event.kind === "assistant:delta") turn.text = readable(event.text);
		else if (event.kind === "tool:start") turn.status = "Reading ERPNext…";
		else if (event.kind === "run:queued" || event.kind === "queue:position")
			turn.status = "Waiting for Jarvis…";
		else if (event.kind === "run:status" && event.status === "waking")
			turn.status = "Waking Jarvis…";
		else if (["run:end", "run:error", "turn:cancelled"].includes(event.kind)) settle();
	}

	function watchReply() {
		clearInterval(timer);
		timer = setInterval(settle, CHECK_EVERY);
	}

	// Read the saved reply: what it names comes with it once Jarvis has finished.
	async function settle() {
		const mine = state.asking;
		if (!mine?.message || mine.reading) return;
		if (Date.now() - mine.since > GIVE_UP_AFTER)
			return fail("Jarvis is taking too long. The answer will be in your Jarvis chats.");
		mine.reading = true;
		try {
			const reply = await read(mine.message);
			if (state.asking !== mine) return;
			if (reply.done) await done(reply);
			else if (reply.text.length > mine.turn.text.length) mine.turn.text = reply.text;
		} catch (e) {
			if (state.asking === mine)
				fail(errorText(e, "The answer couldn't be read. Try again."));
		} finally {
			mine.reading = false;
		}
	}

	async function done(reply) {
		const { turn } = state.asking;
		stop();
		turn.text = reply.text;
		if (reply.error && !reply.text)
			turn.text = "Jarvis couldn't finish this answer. Try again.";
		turn.done = true;
		await finish(reply, turn);
		if (reply.needs_approval)
			await add({
				kind: "note",
				text: "Jarvis proposed a change. Open Jarvis to review it: Sales One only reads.",
			});
	}

	function fail(message) {
		const { turn } = state.asking;
		stop();
		Object.assign(turn, { kind: "error", text: message, done: true });
	}

	function stop() {
		clearInterval(timer);
		state.asking = null;
		state.busy = false;
	}

	// Start over: a reply still on its way is no longer waited for
	function clear() {
		stop();
		Object.assign(state, { turns: [], conversation: null });
	}

	let unlisten = null;
	onMounted(() => {
		startSocket();
		unlisten = onJarvisEvent(onEvent);
		// back on the page while Jarvis was still answering
		if (state.asking?.message) watchReply();
	});
	onBeforeUnmount(() => {
		unlisten?.();
		clearInterval(timer);
	});

	return { end, add, send, clear };
}

function readable(reply) {
	let shown = (reply || "").replace(BLOCKS, "");
	// a fence with no end yet is a block whose name is still being written
	if (shown.split("```").length % 2 === 0) shown = shown.slice(0, shown.lastIndexOf("```"));
	return shown.trim();
}
