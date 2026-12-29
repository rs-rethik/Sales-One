<template>
	<p v-if="!files.length" class="px-4 pb-4 pt-1 text-base text-ink-gray-6">
		No files yet. Files from its emails and WhatsApp chat show here too.
	</p>
	<a
		v-for="file in shown"
		:key="file.name"
		:href="file.url"
		target="_blank"
		rel="noopener"
		class="flex items-center gap-3 border-t border-outline-gray-1 px-4 py-2.5 hover:bg-surface-gray-1 active:bg-surface-gray-2"
	>
		<img
			v-if="file.thumb && !broken.has(file.name)"
			:src="file.thumb"
			alt=""
			loading="lazy"
			class="size-11 shrink-0 rounded-control bg-surface-gray-2 object-cover"
			@error="broken.add(file.name)"
		/>
		<span
			v-else
			class="grid size-11 shrink-0 place-items-center rounded-control bg-surface-gray-2 text-xs font-semibold uppercase text-ink-gray-7"
		>
			<template v-if="ending(file)">{{ ending(file) }}</template>
			<LucidePaperclip v-else class="size-5" />
		</span>
		<span class="flex min-w-0 flex-1 flex-col">
			<span class="truncate text-base text-ink-gray-9" :title="file.file_name">{{
				file.file_name
			}}</span>
			<span class="truncate text-sm text-ink-gray-6"
				>{{ SOURCES[file.source] || "Added here" }} ·
				{{ dayjs(file.creation).format("D MMM YYYY") }}</span
			>
		</span>
	</a>
	<button
		v-if="files.length > shown.length"
		type="button"
		class="border-t border-outline-gray-1 px-4 py-3 text-left text-sm font-medium text-brand-ink hover:bg-surface-gray-1"
		@click="all = true"
	>
		Show all {{ files.length }} files
	</button>
	<router-link
		v-else-if="record.more_in_chat && record.chat"
		:to="{ name: 'ChatThread', params: { name: record.chat } }"
		class="border-t border-outline-gray-1 px-4 py-3 text-sm font-medium text-brand-ink hover:bg-surface-gray-1"
	>
		{{ record.more_in_chat }} older in the WhatsApp chat
	</router-link>
	<div v-if="record.can_edit" class="border-t border-outline-gray-1 p-2">
		<input ref="picker" type="file" multiple class="hidden" @change="add" />
		<button
			type="button"
			class="flex h-11 w-full items-center justify-center gap-2 rounded-control text-sm font-medium text-brand-ink hover:bg-surface-gray-1 disabled:opacity-60"
			:disabled="Boolean(sending)"
			@click="picker.click()"
		>
			<LucidePaperclip class="size-4" /> {{ sending || "Add files" }}
		</button>
	</div>
</template>

<script setup>
// The files of a deal or lead, its emails and its WhatsApp chat, newest first (Record.vue,
// RecordDesk.vue). A tap opens one in a new tab; the browser downloads what it can't show.
import dayjs from "dayjs";
import { computed, reactive, ref } from "vue";
import { toast } from "@/utils/toast";
import { uploadToRecord } from "@/utils/upload";

const FIRST = 5;
const SOURCES = {
	Email: "From an email",
	Comment: "From a comment",
	WhatsApp: "From WhatsApp",
	Lead: "From the lead",
};

const props = defineProps({ record: { type: Object, required: true } });
const emit = defineEmits(["added"]);

const all = ref(false);
const broken = reactive(new Set());
const files = computed(() => props.record.files);
const shown = computed(() => (all.value ? files.value : files.value.slice(0, FIRST)));
// "pdf", "xlsx": says more than one icon for every file
const ending = (file) => file.file_name.match(/\.([a-z0-9]{2,4})$/i)?.[1] || "";

const picker = ref(null);
const sending = ref("");
async function add(event) {
	const picked = [...event.target.files];
	event.target.value = "";
	let done = 0;
	try {
		for (const file of picked) {
			const nth = picked.length > 1 ? ` ${done + 1} of ${picked.length}` : "";
			sending.value = `Adding${nth}…`;
			await uploadToRecord(file, props.record, (share) => {
				sending.value = `Adding${nth}… ${Math.round(share * 100)}%`;
			});
			done += 1;
		}
		toast.success(done > 1 ? `${done} files added` : "File added");
	} catch (e) {
		toast.error(`${picked[done].name} wasn't added. ${e.message}`);
	} finally {
		sending.value = "";
		if (done) emit("added");
	}
}
</script>
