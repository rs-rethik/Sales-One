<template>
	<!-- the reply box, pinned under the conversation, in email's own colours -->
	<footer class="safe-bottom relative shrink-0">
		<div class="px-2 pb-2 pt-1.5 lg:px-12">
			<p
				v-if="!canReply"
				class="flex items-center gap-3 rounded-2xl bg-gm-surface px-3 py-2.5 text-sm text-gm-text border border-gm-divider"
			>
				<LucideMailX class="size-4 shrink-0 text-gm-muted" />
				This mailbox can only receive mail. Ask your admin to turn on sending for it.
			</p>
			<template v-else>
				<ReplySuggestions kind="mail" :name="thread" @pick="useSuggestion" />
				<ul
					v-if="files.length"
					class="mb-1.5 flex flex-wrap gap-1.5"
					aria-label="Attached files"
				>
					<li
						v-for="(file, i) in files"
						:key="file.name"
						class="flex max-w-[14rem] items-center gap-1.5 rounded-full bg-gm-surface py-1 pl-3 pr-1 text-sm text-gm-text border border-gm-divider"
					>
						<LucideFileText class="size-4 shrink-0 text-gm-muted" />
						<span class="truncate">{{ file.file_name }}</span>
						<button
							type="button"
							class="tap grid size-6 place-items-center rounded-full text-gm-muted hover:bg-gm-hover"
							:aria-label="`Remove ${file.file_name}`"
							@click="files.splice(i, 1)"
						>
							<LucideX class="size-3.5" />
						</button>
					</li>
				</ul>
				<p
					v-if="canUndo"
					class="mb-1.5 ml-1 flex w-fit items-center gap-2 rounded-full bg-gm-surface px-3 py-1 text-[13px] text-gm-muted border border-gm-divider"
					role="status"
				>
					Spelling and grammar fixed
					<button type="button" class="font-semibold text-gm-blue" @click="undo">
						Undo
					</button>
				</p>
				<form class="flex items-end gap-1.5" @submit.prevent="submit">
					<div
						class="flex min-w-0 flex-1 flex-col rounded-[1.5rem] bg-gm-surface border border-gm-divider"
					>
						<!-- an earlier mail picked with its Reply button: say which, and offer the way back -->
						<p
							v-if="answering"
							class="mx-2 mt-2 flex items-center gap-2 rounded-xl border-l-4 border-gm-blue bg-gm-blue-soft py-1.5 pl-3 pr-1 text-[13px] text-gm-text"
						>
							<span class="min-w-0 flex-1">
								<span class="block truncate font-semibold text-gm-blue">
									Replying to {{ answeringWho }} · {{ answeringWhen }}
								</span>
								<span class="block truncate text-gm-muted">{{
									answeringText
								}}</span>
							</span>
							<button
								type="button"
								class="tap grid size-8 shrink-0 place-items-center rounded-full text-gm-muted hover:bg-gm-hover"
								aria-label="Reply to the latest mail instead"
								@click="emit('latest')"
							>
								<LucideX class="size-4" />
							</button>
						</p>
						<!-- whom the reply reaches, as an email needs; one tap adds everyone on it -->
						<p class="flex items-center gap-2 px-4 pt-2 text-[12.5px] text-gm-muted">
							<span class="min-w-0 flex-1 truncate">To {{ toText }}</span>
							<button
								v-if="canAll"
								type="button"
								class="shrink-0 font-semibold text-gm-blue"
								:aria-pressed="all"
								@click="all = !all"
							>
								{{ all ? "Sender only" : "Reply all" }}
							</button>
						</p>
						<div class="flex items-end px-1">
							<textarea
								ref="box"
								v-model="text"
								rows="1"
								placeholder="Reply by email"
								aria-label="Reply text"
								class="max-h-40 min-h-11 min-w-0 flex-1 resize-none border-0 bg-transparent px-3 py-2.5 text-base text-gm-text placeholder:text-gm-muted focus:ring-0"
								@keydown.enter.ctrl.exact.prevent="submit"
								@keydown.enter.meta.exact.prevent="submit"
							/>
							<label
								class="tap grid size-11 shrink-0 cursor-pointer place-items-center rounded-full text-gm-muted hover:bg-gm-hover"
								:title="uploading ? 'Uploading…' : 'Attach files'"
							>
								<LucideLoaderCircle v-if="uploading" class="size-5 animate-spin" />
								<LucidePaperclip v-else class="size-5" />
								<input
									type="file"
									multiple
									class="sr-only"
									aria-label="Attach files"
									:disabled="uploading"
									@change="attach"
								/>
							</label>
							<button
								v-if="boot.has_ai && text.trim()"
								type="button"
								class="tap grid size-11 shrink-0 place-items-center rounded-full text-gm-blue hover:bg-gm-hover disabled:opacity-60"
								:aria-label="
									fixing
										? 'Fixing spelling and grammar'
										: 'Fix spelling and grammar'
								"
								:title="fixing ? 'Fixing…' : 'Fix spelling and grammar'"
								:disabled="fixing"
								@click="fix"
							>
								<LucideLoaderCircle v-if="fixing" class="size-5 animate-spin" />
								<LucideSpellCheck v-else class="size-5" />
							</button>
						</div>
					</div>
					<button
						type="submit"
						class="tap grid size-12 shrink-0 place-items-center rounded-full bg-gm-blue text-gm-surface transition-[opacity,transform] active:scale-95 disabled:opacity-50"
						:disabled="!canSend"
						aria-label="Send"
					>
						<LucideSendHorizontal class="size-5" />
					</button>
				</form>
				<p
					v-if="error || fixError"
					class="px-2 pt-1.5 text-sm text-ink-red-6"
					role="alert"
				>
					{{ error || fixError }}
				</p>
			</template>
		</div>
	</footer>
</template>

<script setup>
// The reply box of an email conversation, pinned under it: type, attach, Fix, send. The reply
// goes from the thread's mailbox to the sender of the latest mail, or of an earlier one the user
// picked, and with Reply all to everyone on it. Ctrl Enter sends; Enter breaks the line, as a
// mail has paragraphs.
import dayjs from "dayjs";
import { computed, nextTick, ref, watch } from "vue";
import ReplySuggestions from "@/components/ReplySuggestions.vue";
import { boot } from "@/boot";
import { useFix } from "@/utils/fix";
import { mailText, personName } from "@/utils/mail";
import { uploadPrivateFile } from "@/utils/upload";

const props = defineProps({
	thread: { type: String, required: true },
	canReply: { type: Boolean, default: false },
	// the addresses a reply reaches: to the sender, and to everyone
	to: { type: Array, default: () => [] },
	toAll: { type: Array, default: () => [] },
	// an earlier mail this reply answers; without one it answers the latest
	answering: { type: Object, default: null },
	// sends the reply; resolves to "" or to why it failed
	send: { type: Function, required: true },
});

// latest: the user went back to answering the latest mail
const emit = defineEmits(["latest"]);
// true when the reply goes to everyone on the mail
const all = defineModel("all", { type: Boolean, default: false });

const box = ref(null);
const text = ref("");
const files = ref([]);
const uploading = ref(false);
const sending = ref(false);
const error = ref("");
const { fix, undo, fixing, error: fixError, canUndo } = useFix(text, "email");

const canAll = computed(() => props.toAll.length > props.to.length);
const toText = computed(
	() => (all.value ? props.toAll : props.to).map(personName).join(", ") || "the sender"
);
const answeringWho = computed(() =>
	props.answering.sent_or_received === "Sent"
		? "your mail"
		: props.answering.sender_full_name || personName(props.answering.sender)
);
const answeringWhen = computed(() =>
	dayjs(props.answering.communication_date).format("D MMM, h:mm a")
);
const answeringText = computed(() =>
	mailText(props.answering.content).replace(/\s+/g, " ").trim()
);
// a mail's Reply button brings the reply box up, ready to type
defineExpose({ focus: () => box.value?.focus() });
const canSend = computed(
	() => !sending.value && !uploading.value && (text.value.trim() || files.value.length)
);

// the box fits its text however it changes: typing, a suggestion, Fix or Undo, sending
watch(text, () =>
	nextTick(() => {
		const el = box.value;
		if (!el) return;
		el.style.height = "auto";
		el.style.height = `${el.scrollHeight}px`;
	})
);

// a picked AI suggestion goes into the box to edit, not straight to the customer
function useSuggestion(reply) {
	text.value = reply;
	box.value?.focus();
}

async function attach(event) {
	const picked = [...event.target.files];
	event.target.value = "";
	uploading.value = true;
	error.value = "";
	try {
		for (const file of picked) files.value.push(await uploadPrivateFile(file, file.name));
	} catch (e) {
		error.value = `A file couldn't be attached: ${e.message}`;
	} finally {
		uploading.value = false;
	}
}

// The reply shows in the conversation at once; if it fails, what was typed comes back.
async function submit() {
	if (!canSend.value) return;
	const draft = { text: text.value, files: files.value, all: all.value };
	text.value = "";
	files.value = [];
	error.value = "";
	sending.value = true;
	const problem = await props.send(draft);
	sending.value = false;
	if (!problem) return;
	text.value = draft.text;
	files.value = draft.files;
	error.value = problem;
}
</script>
