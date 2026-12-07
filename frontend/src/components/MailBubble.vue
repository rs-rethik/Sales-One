<template>
	<div class="mail-bubble flex" :class="mine ? 'justify-end' : 'justify-start'">
		<!-- a mail as a card: the customer's white on the left, ours light blue on the right -->
		<article
			class="flex min-w-0 flex-col rounded-2xl border pb-1.5 pt-2 text-[15px] leading-[1.45] text-gm-text"
			:class="[
				// a designed mail gets the phone's width: its own layout needs every pixel
				rich ? 'px-1.5 sm:px-3' : 'px-3',
				mine ? 'bg-gm-blue-soft' : 'bg-gm-surface',
				answered ? 'border-gm-blue' : mine ? 'border-transparent' : 'border-gm-divider',
				rich ? 'w-full max-w-[34rem]' : 'max-w-[88%] sm:max-w-[70%]',
			]"
			:aria-label="`${mine ? 'Sent by' : 'From'} ${from}`"
		>
			<!-- who wrote; tap for the addresses and the full date -->
			<button
				type="button"
				class="flex items-center gap-1 pb-0.5 text-left text-[13px] font-semibold text-gm-blue"
				:aria-expanded="details"
				@click="details = !details"
			>
				<span class="truncate">{{ from }}</span>
				<LucideChevronDown
					class="size-3.5 shrink-0 transition-transform duration-200"
					:class="details && 'rotate-180'"
				/>
			</button>
			<dl
				v-if="details"
				class="mb-1 grid grid-cols-[auto_1fr] gap-x-2 gap-y-0.5 rounded-md bg-[color-mix(in_srgb,currentColor_9%,transparent)] px-2 py-1.5 text-[12.5px] text-gm-muted"
			>
				<dt>From</dt>
				<dd class="break-all text-gm-text">{{ item.sender }}</dd>
				<dt>To</dt>
				<dd class="break-all text-gm-text">{{ item.recipients }}</dd>
				<template v-if="item.cc">
					<dt>Cc</dt>
					<dd class="break-all text-gm-text">{{ item.cc }}</dd>
				</template>
				<dt>Date</dt>
				<dd class="text-gm-text">{{ mailFullDate(item.communication_date) }}</dd>
			</dl>

			<!-- a designed mail keeps its own look on a white card; a written one is plain text -->
			<MailBody
				v-if="rich"
				:html="item.content"
				:show-quoted="quoted"
				class="my-0.5 rounded-md"
			/>
			<p v-else-if="text" class="whitespace-pre-wrap break-words">
				<template v-for="(part, i) in parts" :key="i">
					<a
						v-if="part.link"
						:href="part.text"
						target="_blank"
						rel="noopener noreferrer"
						class="text-gm-blue underline"
						>{{ part.text }}</a
					>
					<template v-else>{{ part.text }}</template>
				</template>
			</p>
			<p v-else-if="!item.attachments?.length" class="italic text-gm-muted">
				No text in this mail.
			</p>
			<button
				v-if="hasQuoted"
				type="button"
				class="mt-1 w-fit rounded-full bg-[color-mix(in_srgb,currentColor_9%,transparent)] px-2.5 text-sm font-bold leading-5 tracking-widest text-gm-muted"
				:aria-label="quoted ? 'Hide the earlier mails' : 'Show the earlier mails'"
				:aria-expanded="quoted"
				@click="quoted = !quoted"
			>
				···
			</button>

			<ul
				v-if="item.attachments?.length"
				class="mt-1 flex flex-col gap-1"
				aria-label="Attachments"
			>
				<li v-for="file in item.attachments" :key="file.name">
					<a
						:href="file.url"
						target="_blank"
						rel="noopener"
						class="flex items-center gap-2 rounded-md bg-[color-mix(in_srgb,currentColor_9%,transparent)] px-2 py-2 text-sm"
					>
						<LucideFileText class="size-5 shrink-0 text-gm-muted" />
						<span class="min-w-0 flex-1 truncate">{{ file.file_name }}</span>
						<span class="shrink-0 text-xs text-gm-muted">{{
							fileSize(file.file_size)
						}}</span>
					</a>
				</li>
			</ul>

			<RouterLink
				v-if="item.record"
				:to="{
					name: item.record.doctype === 'CRM Deal' ? 'Deal' : 'Lead',
					params: { name: item.record.name },
				}"
				class="mt-1 flex w-fit items-center gap-1.5 rounded-full bg-[color-mix(in_srgb,currentColor_9%,transparent)] px-2.5 py-1 text-[13px] font-medium text-gm-text"
			>
				<LucideBriefcase class="size-3.5" />
				{{ item.record.doctype === "CRM Deal" ? "Deal" : "Lead" }}: {{ item.record.title }}
			</RouterLink>

			<!-- any mail can be answered, as in a mailbox: to its sender, or to everyone on it -->
			<footer class="mt-1 flex items-center gap-1">
				<template v-if="canReply && !item.pending">
					<button
						type="button"
						class="tap -ml-1.5 flex items-center gap-1 rounded-full px-2 py-1 text-[13px] font-medium text-gm-blue hover:bg-[color-mix(in_srgb,currentColor_9%,transparent)]"
						@click="emit('reply', false)"
					>
						<LucideReply class="size-4" />
						Reply
					</button>
					<button
						v-if="others"
						type="button"
						class="tap flex items-center gap-1 rounded-full px-2 py-1 text-[13px] font-medium text-gm-blue hover:bg-[color-mix(in_srgb,currentColor_9%,transparent)]"
						@click="emit('reply', true)"
					>
						<LucideReplyAll class="size-4" />
						Reply all
					</button>
				</template>
				<span
					class="ml-auto flex items-center gap-1 pl-3 text-[11px] leading-4 tabular-nums text-gm-muted"
				>
					<span v-if="item.failed" class="font-medium text-ink-red-6">Not sent</span>
					{{ dayjs(item.communication_date).format("h:mm a") }}
					<LucideClock v-if="item.pending" class="size-3.5" title="Sending" />
					<LucideCheck v-else-if="mine && !item.failed" class="size-4" title="Sent" />
				</span>
			</footer>
		</article>
	</div>
</template>

<script setup>
// One mail in an email conversation, as a card. A written mail shows as text; a designed
// one (tables, pictures) shows in its own frame (MailBody.vue). The earlier mails a reply quotes
// stay folded behind ···.
import dayjs from "dayjs";
import { computed, ref } from "vue";
import MailBody from "@/components/MailBody.vue";
import {
	fileSize,
	hasOthers,
	hasQuotedMail,
	isRichMail,
	mailFullDate,
	mailText,
	personName,
} from "@/utils/mail";

const props = defineProps({
	item: { type: Object, required: true },
	// the mailbox's own address, left out of the people a reply reaches
	own: { type: String, default: "" },
	canReply: { type: Boolean, default: false },
	// true while the reply box answers this mail
	answered: { type: Boolean, default: false },
});
// reply(toAll): the user wants to answer this mail
const emit = defineEmits(["reply"]);

const details = ref(false);
const quoted = ref(false);

const mine = computed(() => props.item.sent_or_received === "Sent");
const from = computed(() =>
	mine.value ? "You" : props.item.sender_full_name || personName(props.item.sender)
);
const others = computed(() => hasOthers(props.item, props.own));
const rich = computed(() => isRichMail(props.item.content));
const hasQuoted = computed(() => hasQuotedMail(props.item.content));
const text = computed(() =>
	rich.value ? "" : mailText(props.item.content, { quoted: quoted.value })
);
// web addresses in the text become links; everything else stays text
const parts = computed(() =>
	text.value
		.split(/(https?:\/\/[^\s<>()]+)/g)
		.filter(Boolean)
		.map((part) => ({ text: part, link: /^https?:\/\//.test(part) }))
);
</script>

<style scoped>
/* a new mail eases in from below, like a message arriving */
.mail-bubble {
	animation: bubble-in 0.22s cubic-bezier(0.2, 0.8, 0.2, 1) both;
}
@keyframes bubble-in {
	from {
		opacity: 0;
		transform: translateY(8px);
	}
}
@media (prefers-reduced-motion: reduce) {
	.mail-bubble {
		animation: none;
	}
}
</style>
