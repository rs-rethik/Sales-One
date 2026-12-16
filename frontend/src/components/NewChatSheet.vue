<template>
	<BottomSheet
		v-model="open"
		title="New WhatsApp chat"
		:subtitle="record ? `With ${record.title}` : 'Write first to a customer'"
	>
		<form class="flex flex-col gap-3 px-5 pb-5" @submit.prevent="send">
			<p v-if="!numbers.length" class="text-base text-ink-gray-6">
				You have no WhatsApp number to write from. Ask your manager to give you one in
				Pranera Connect.
			</p>
			<template v-else>
				<FormField v-if="numbers.length > 1" v-slot="{ id }" label="From">
					<SelectField
						:id="id"
						v-model="from"
						label="From"
						:options="numbers.map((n) => ({ label: n.label, value: n.name }))"
					/>
				</FormField>
				<p v-else class="text-sm text-ink-gray-6">From {{ numbers[0].label }}</p>
				<FormField v-slot="{ id }" label="Customer's WhatsApp number">
					<MobileInput :id="id" v-model="phone" />
				</FormField>

				<!-- a Meta number may write first only with an approved template (WhatsApp's rule) -->
				<template v-if="isMeta">
					<p v-if="loadingTemplates" class="text-sm text-ink-gray-6">
						Loading templates…
					</p>
					<p v-else-if="!templates.length" class="text-sm text-ink-gray-6">
						This number can start a chat only with an approved template, and there are
						none yet. Ask your manager to add one in Pranera Connect.
					</p>
					<template v-else>
						<FormField v-slot="{ id }" label="Template">
							<SelectField
								:id="id"
								v-model="picked"
								label="Template"
								:options="
									templates.map((t) => ({ label: t.label, value: t.name }))
								"
							/>
						</FormField>
						<template v-if="template">
							<p
								class="whitespace-pre-wrap rounded-field bg-surface-gray-2 px-3 py-2 text-sm text-ink-gray-8"
							>
								{{ preview }}
							</p>
							<FormField
								v-for="n in template.params"
								:key="n"
								v-slot="{ id }"
								:label="`Value ${n}`"
							>
								<input
									:id="id"
									v-model="values[n - 1]"
									type="text"
									class="field"
								/>
							</FormField>
						</template>
					</template>
				</template>
				<FormField v-else v-slot="{ id }" label="Message">
					<textarea
						:id="id"
						v-model="text"
						rows="4"
						class="field min-h-24 resize-none py-2.5"
						placeholder="Hello, this is from Pranera…"
					/>
				</FormField>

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
// A new WhatsApp chat: from one of the user's numbers to a customer's, with a first message (or an
// approved template from a Meta number). Pranera Connect makes the chat (compose.start_chat) and,
// when it is started from a lead or deal, links it there.
import { Button } from "frappe-ui";
import { computed, ref, watch } from "vue";
import { useRouter } from "vue-router";
import BottomSheet from "@/components/BottomSheet.vue";
import FormField from "@/components/FormField.vue";
import MobileInput from "@/components/MobileInput.vue";
import SelectField from "@/components/SelectField.vue";
import { chats } from "@/chats";
import { ui } from "@/ui";
import { errorText, get, post } from "@/utils/api";
import { mobileProblem } from "@/utils/phone";

const router = useRouter();

const open = computed({
	get: () => ui.compose?.kind === "whatsapp",
	set: (value) => !value && (ui.compose = null),
});
const record = computed(() => ui.compose?.record || null);
const numbers = computed(() => chats.inboxes);

const from = ref("");
const phone = ref("");
const text = ref("");
const templates = ref([]);
const loadingTemplates = ref(false);
const picked = ref("");
const values = ref([]);
const sending = ref(false);
const error = ref("");

const isMeta = computed(() => numbers.value.find((n) => n.name === from.value)?.source === "Meta");
const template = computed(() => templates.value.find((t) => t.name === picked.value));
const preview = computed(() =>
	(template.value?.body || "").replace(
		/\{\{(\d+)\}\}/g,
		(all, n) => values.value[n - 1]?.trim() || all
	)
);
const ready = computed(() => {
	if (sending.value || !phone.value || mobileProblem(phone.value)) return false;
	if (!isMeta.value) return Boolean(text.value.trim());
	return (
		template.value &&
		Array.from({ length: template.value.params }, (_, i) => values.value[i]?.trim()).every(
			Boolean
		)
	);
});

// each time it opens: the record's number, and the drafted message if it came with one
watch(open, async (isOpen) => {
	if (!isOpen) return;
	phone.value = ui.compose.phone || "";
	text.value = ui.compose.text || "";
	picked.value = "";
	error.value = "";
	if (!numbers.value.length) chats.inboxes = await get("sales_one.api.chat.get_inboxes");
	if (!numbers.value.some((n) => n.name === from.value))
		from.value = numbers.value[0]?.name || "";
});

watch(from, async (number) => {
	templates.value = [];
	picked.value = "";
	if (!number || !isMeta.value) return;
	loadingTemplates.value = true;
	try {
		templates.value = await get("periskope_connector.api.compose.meta_templates", { number });
	} catch (e) {
		error.value = errorText(e, "Templates couldn't be loaded. Try again.");
	} finally {
		loadingTemplates.value = false;
	}
});
watch(picked, () => (values.value = []));

async function send() {
	if (!ready.value) return;
	sending.value = true;
	error.value = "";
	try {
		const started = await post("periskope_connector.api.compose.start_chat", {
			number: from.value,
			phone: phone.value,
			...(isMeta.value
				? { template: picked.value, params: values.value.slice(0, template.value.params) }
				: { text: text.value.trim() }),
		});
		if (record.value) await linkTo(started.chat, record.value);
		ui.compose = null;
		router.push({ name: "ChatThread", params: { name: started.chat } });
	} catch (e) {
		error.value = errorText(e, "The message wasn't sent. Try again.");
	} finally {
		sending.value = false;
	}
}

// The chat is linked to the lead or deal it was started from. If that is refused, the message is
// still sent, and Pranera Connect links the chat by the customer's number.
async function linkTo(chat, { doctype, name }) {
	try {
		await post("periskope_connector.api.crm_panel.link_record", {
			chat_name: chat,
			doctype,
			name,
		});
	} catch {
		// linked by number instead (see above)
	}
}
</script>
