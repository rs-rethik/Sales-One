<template>
	<BottomSheet
		v-model="open"
		title="New email"
		:subtitle="record ? `To ${record.title}` : 'From your mailbox'"
	>
		<form class="flex flex-col gap-3 px-5 pb-5" @submit.prevent="send">
			<p v-if="!mailboxes.length" class="text-base text-ink-gray-6">
				None of your mailboxes can send mail. Ask your manager to turn on sending for one
				in Desk.
			</p>
			<template v-else>
				<FormField v-if="mailboxes.length > 1" v-slot="{ id }" label="From">
					<SelectField
						:id="id"
						v-model="from"
						label="From"
						:options="mailboxes.map((m) => ({ label: m.email, value: m.name }))"
					/>
				</FormField>
				<p v-else class="text-sm text-ink-gray-6">From {{ mailboxes[0].email }}</p>
				<FormField v-slot="{ id }" label="To" hint="Separate addresses with commas">
					<input
						:id="id"
						v-model="to"
						type="email"
						multiple
						inputmode="email"
						autocapitalize="off"
						autocomplete="off"
						spellcheck="false"
						class="field"
						placeholder="name@company.in"
					/>
				</FormField>
				<button
					v-if="!showCc"
					type="button"
					class="tap -mt-1 self-start text-sm font-medium text-ink-blue-7"
					@click="showCc = true"
				>
					Add Cc
				</button>
				<FormField v-else v-slot="{ id }" label="Cc">
					<input
						:id="id"
						v-model="cc"
						type="email"
						multiple
						inputmode="email"
						autocapitalize="off"
						autocomplete="off"
						spellcheck="false"
						class="field"
					/>
				</FormField>
				<FormField v-slot="{ id }" label="Subject">
					<input :id="id" v-model="subject" type="text" class="field" />
				</FormField>
				<FormField v-slot="{ id }" label="Message">
					<textarea
						:id="id"
						v-model="text"
						rows="6"
						class="field min-h-32 resize-none py-2.5"
					/>
				</FormField>

				<ul v-if="files.length" class="flex flex-wrap gap-1.5" aria-label="Attached files">
					<li
						v-for="(file, i) in files"
						:key="file.name"
						class="flex max-w-[14rem] items-center gap-1.5 rounded-full border border-outline-gray-2 py-1 pl-3 pr-1 text-sm text-ink-gray-8"
					>
						<LucideFileText class="size-4 shrink-0 text-ink-gray-5" />
						<span class="truncate">{{ file.file_name }}</span>
						<button
							type="button"
							class="grid size-6 shrink-0 place-items-center rounded-full hover:bg-surface-gray-2"
							:aria-label="`Remove ${file.file_name}`"
							@click="files.splice(i, 1)"
						>
							<LucideX class="size-3.5" />
						</button>
					</li>
				</ul>
				<label
					class="tap flex cursor-pointer items-center gap-2 self-start rounded-field px-1 py-1 text-sm font-medium text-ink-gray-8"
					:class="uploading && 'pointer-events-none opacity-60'"
				>
					<LucideLoaderCircle v-if="uploading" class="size-4 animate-spin" />
					<LucidePaperclip v-else class="size-4" />
					{{ uploading ? "Attaching…" : "Attach files" }}
					<input type="file" multiple class="sr-only" @change="attach" />
				</label>

				<p v-if="error" role="alert" class="text-sm text-ink-red-7">{{ error }}</p>
				<Button
					type="submit"
					variant="solid"
					size="lg"
					:loading="sending"
					:disabled="!ready"
				>
					<template #prefix><LucideSend class="size-4" /></template>
					Send
				</Button>
			</template>
		</form>
	</BottomSheet>
</template>

<script setup>
// A new email from one of the user's mailboxes (those a manager shared in Sales One Settings that
// can send). Started from a lead or deal, it is kept on that record's timeline.
import { Button } from "frappe-ui";
import { computed, ref, watch } from "vue";
import { useRouter } from "vue-router";
import BottomSheet from "@/components/BottomSheet.vue";
import FormField from "@/components/FormField.vue";
import SelectField from "@/components/SelectField.vue";
import { mail } from "@/mail";
import { ui } from "@/ui";
import { errorText, get, post } from "@/utils/api";
import { uploadPrivateFile } from "@/utils/upload";

const router = useRouter();

const open = computed({
	get: () => ui.compose?.kind === "email",
	set: (value) => !value && (ui.compose = null),
});
const record = computed(() => ui.compose?.record || null);
const mailboxes = computed(() => mail.mailboxes.filter((m) => m.can_reply));

const from = ref("");
const to = ref("");
const cc = ref("");
const showCc = ref(false);
const subject = ref("");
const text = ref("");
const files = ref([]);
const uploading = ref(false);
const sending = ref(false);
const error = ref("");

const ready = computed(
	() =>
		!sending.value &&
		!uploading.value &&
		from.value &&
		to.value.trim() &&
		subject.value.trim() &&
		(text.value.trim() || files.value.length)
);

// each time it opens: the record's address and a drafted message, if any; the rest empty
watch(open, async (isOpen) => {
	if (!isOpen) return;
	to.value = ui.compose.email || "";
	cc.value = "";
	showCc.value = false;
	subject.value = ui.compose.subject || "";
	text.value = ui.compose.text || "";
	files.value = [];
	error.value = "";
	if (!mail.mailboxes.length) mail.mailboxes = await get("sales_one.api.mail.get_mailboxes");
	if (!mailboxes.value.some((m) => m.name === from.value))
		from.value = mailboxes.value[0]?.name || "";
});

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

async function send() {
	if (!ready.value) return;
	sending.value = true;
	error.value = "";
	try {
		const made = await post("sales_one.api.mail.send_new", {
			account: from.value,
			to: to.value,
			cc: cc.value || undefined,
			subject: subject.value.trim(),
			text: text.value,
			files: files.value.map((f) => f.name),
			doctype: record.value?.doctype,
			name: record.value?.name,
		});
		ui.compose = null;
		router.push({ name: "MailThread", params: { thread: made.thread } });
	} catch (e) {
		error.value = errorText(e, "The email wasn't sent. Try again.");
	} finally {
		sending.value = false;
	}
}
</script>
