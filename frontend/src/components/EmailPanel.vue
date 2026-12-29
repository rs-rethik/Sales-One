<template>
	<SidePanel v-model="open" :title="item?.title || 'Email'">
		<template #badge><StatusBadge :badge="mail?.status || item?.status" /></template>
		<div v-if="error" class="flex flex-col items-start gap-3 p-5">
			<p class="text-base text-ink-gray-8">{{ error }}</p>
			<Button @click="load">Try again</Button>
		</div>
		<div v-else-if="!mail" class="flex flex-col gap-3 p-5" aria-busy="true">
			<div class="h-14 animate-pulse rounded-card bg-surface-gray-2" />
			<div class="h-72 animate-pulse rounded-card bg-surface-gray-2" />
		</div>
		<template v-else>
			<dl class="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 px-5 py-4 text-sm">
				<template v-for="line in lines" :key="line.label">
					<dt class="text-ink-gray-6">{{ line.label }}</dt>
					<dd class="min-w-0 text-ink-gray-9 [overflow-wrap:anywhere]">
						{{ line.value }}
					</dd>
				</template>
			</dl>
			<FileChips v-if="mail.files.length" :files="mail.files" class="px-5 pb-4" />
			<div class="border-t border-outline-gray-1 px-2 py-3">
				<p v-if="!mail.content" class="px-3 text-base text-ink-gray-6">
					This email has no text.
				</p>
				<MailBody v-else :html="mail.content" show-quoted />
			</div>
		</template>
	</SidePanel>
</template>

<script setup>
// An email of a deal or lead as it was sent, beside the record (TimeLine.vue).
import { Button } from "frappe-ui";
import dayjs from "dayjs";
import { computed, ref, watch } from "vue";
import FileChips from "@/components/FileChips.vue";
import MailBody from "@/components/MailBody.vue";
import SidePanel from "@/components/SidePanel.vue";
import StatusBadge from "@/components/StatusBadge.vue";
import { errorText, get } from "@/utils/api";

const open = defineModel({ type: Boolean, default: false });
const props = defineProps({
	record: { type: Object, required: true },
	// the email's line in the timeline
	item: { type: Object, default: null },
});

const mail = ref(null);
const error = ref("");
async function load() {
	const email = props.item.email;
	mail.value = null;
	error.value = "";
	try {
		const answer = await get("sales_one.api.pipeline.get_email", {
			doctype: props.record.doctype,
			name: props.record.name,
			email,
		});
		// another email was opened meanwhile
		if (props.item?.email === email) mail.value = answer;
	} catch (e) {
		if (props.item?.email === email)
			error.value = errorText(e, "The email couldn't be loaded. Try again.");
	}
}
watch(open, (value) => value && load());

const lines = computed(() => {
	const {
		sender,
		sender_full_name: name,
		recipients,
		cc,
		communication_date: date,
	} = mail.value;
	return [
		{ label: "From", value: name && name !== sender ? `${name} <${sender}>` : sender },
		{ label: "To", value: recipients },
		{ label: "Cc", value: cc },
		{ label: "Date", value: date && dayjs(date).format("D MMM YYYY, h:mm A") },
	].filter((line) => line.value);
});
</script>
