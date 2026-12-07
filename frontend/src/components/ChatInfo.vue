<template>
	<section
		class="flex min-h-0 min-w-0 flex-1 flex-col bg-wa-chip"
		:aria-label="isGroup ? 'Group info' : 'Contact info'"
	>
		<header
			class="safe-top box-content flex h-16 shrink-0 items-center gap-2 bg-wa-panel px-2 lg:px-4"
		>
			<a
				:href="router.resolve({ name: 'ChatThread', params: { name } }).href"
				@click.prevent="goBack(router, { name: 'ChatThread', params: { name } })"
				class="tap grid size-10 shrink-0 place-items-center rounded-full text-wa-text hover:bg-wa-chip"
				aria-label="Back to the chat"
			>
				<LucideArrowLeft class="size-5 lg:hidden" />
				<LucideX class="hidden size-5 lg:block" />
			</a>
			<h2 class="text-[17px] font-medium text-wa-text">
				{{ isGroup ? "Group info" : "Contact info" }}
			</h2>
		</header>

		<div class="min-h-0 flex-1 overflow-y-auto">
			<p v-if="error" class="m-4 rounded-lg bg-wa-panel p-4 text-base text-wa-text">
				{{ error }}
			</p>
			<div
				v-else-if="!data"
				class="flex flex-col items-center gap-3 bg-wa-panel px-4 py-8"
				aria-busy="true"
				aria-label="Loading"
			>
				<span class="size-28 animate-pulse rounded-full bg-wa-chip" />
				<span class="h-6 w-40 animate-pulse rounded bg-wa-chip" />
				<span class="h-4 w-28 animate-pulse rounded bg-wa-chip" />
			</div>
			<template v-else>
				<!-- who: the picture, the name, the number and the inbox it writes to -->
				<div class="flex flex-col items-center bg-wa-panel px-4 pb-5 pt-6 text-center">
					<span
						class="grid size-28 place-items-center rounded-full bg-wa-chip text-4xl font-semibold text-wa-icon"
						aria-hidden="true"
					>
						<LucideUsers v-if="isGroup" class="size-12" />
						<template v-else>{{ initials(title) }}</template>
					</span>
					<h3 class="mt-4 text-[1.375rem] font-medium leading-7 text-wa-text">
						{{ title }}
					</h3>
					<p v-if="phone && phone !== title" class="mt-1 text-base text-wa-muted">
						{{ phone }}
					</p>
					<p v-if="isGroup && members" class="mt-1 text-base text-wa-muted">
						Group · {{ members.member_count }} members
					</p>
					<p
						v-if="isGroup && members?.description"
						class="mt-2 line-clamp-3 max-w-sm text-sm text-wa-text"
					>
						{{ members.description }}
					</p>
					<p class="mt-0.5 text-sm text-wa-muted">On {{ chat.number_label }}</p>

					<div class="mt-5 flex w-full max-w-sm justify-center gap-3">
						<a v-if="callLink" :href="callLink" class="action">
							<LucidePhone class="size-5 text-wa-green-deep" />
							Call
						</a>
						<router-link :to="{ name: 'ChatThread', params: { name } }" class="action">
							<LucideMessageCircle class="size-5 text-wa-green-deep" />
							Message
						</router-link>
						<router-link v-if="recordLink" :to="recordLink" class="action">
							<LucideBriefcase class="size-5 text-wa-green-deep" />
							{{ record.doctype === "CRM Deal" ? "Deal" : "Lead" }}
						</router-link>
					</div>
				</div>

				<!-- the lead or deal this chat follows -->
				<div v-if="record" class="card">
					<p class="card-title">{{ record.doctype === "CRM Deal" ? "Deal" : "Lead" }}</p>
					<p v-if="record.hidden" class="text-base text-wa-muted">
						Linked to a {{ record.doctype === "CRM Deal" ? "deal" : "lead" }} you can't
						open.
					</p>
					<router-link
						v-else
						:to="recordLink"
						class="-mx-2 flex items-center gap-3 rounded-lg px-2 py-1.5 hover:bg-wa-chip"
					>
						<span class="flex min-w-0 flex-1 flex-col gap-0.5">
							<span class="truncate text-base font-medium text-wa-text">{{
								record.title
							}}</span>
							<span class="truncate text-sm text-wa-muted">
								{{ recordLine }}
							</span>
						</span>
						<span
							v-if="record.status"
							class="shrink-0 rounded-full bg-wa-pill px-2.5 text-xs font-medium leading-6 text-wa-pill-ink"
							>{{ record.status }}</span
						>
						<LucideChevronRight class="size-4 shrink-0 text-wa-muted" />
					</router-link>
				</div>

				<!-- what the AI read in the customer's messages -->
				<div v-if="data.tags.length" class="card">
					<p class="card-title">AI tags</p>
					<div class="flex flex-wrap gap-2">
						<span
							v-for="tag in data.tags"
							:key="tag.tag"
							class="rounded-full bg-wa-chip px-3 text-sm leading-7 text-wa-text"
							>{{ tagName(tag.tag) }}
							<span class="tabular-nums text-wa-muted">{{ tag.count }}</span></span
						>
					</div>
				</div>

				<!-- photos and videos, then documents: the latest few, like WhatsApp -->
				<div class="card">
					<p class="card-title flex items-baseline justify-between">
						Media and docs
						<span class="text-sm font-normal tabular-nums text-wa-muted">{{
							data.media_count + data.docs_count
						}}</span>
					</p>
					<p
						v-if="!data.media_count && !data.docs_count"
						class="text-base text-wa-muted"
					>
						No photos or documents in this chat yet.
					</p>
					<div v-if="data.media.length" class="grid grid-cols-3 gap-1.5">
						<a
							v-for="item in data.media"
							:key="item.name"
							:href="mediaUrl(item.name)"
							target="_blank"
							rel="noopener"
							class="relative aspect-square overflow-hidden rounded-md bg-wa-chip"
							:aria-label="item.message_type === 'video' ? 'Video' : 'Photo'"
						>
							<img
								v-if="item.message_type === 'image'"
								:src="mediaUrl(item.name, true)"
								class="size-full object-cover"
								loading="lazy"
								alt=""
							/>
							<span v-else class="grid size-full place-items-center text-wa-icon">
								<LucidePlay class="size-7" />
							</span>
						</a>
					</div>
					<ul v-if="data.docs.length" class="mt-2 flex flex-col">
						<li v-for="doc in data.docs" :key="doc.name">
							<a
								:href="mediaUrl(doc.name)"
								target="_blank"
								rel="noopener"
								class="-mx-2 flex items-center gap-3 rounded-lg px-2 py-2 hover:bg-wa-chip"
							>
								<span
									class="grid size-10 shrink-0 place-items-center rounded-lg bg-wa-chip text-wa-icon"
								>
									<LucideFileText class="size-5" />
								</span>
								<span class="flex min-w-0 flex-1 flex-col">
									<span class="truncate text-base text-wa-text">{{
										doc.media_filename || "Document"
									}}</span>
									<span class="text-xs text-wa-muted">{{ docLine(doc) }}</span>
								</span>
							</a>
						</li>
					</ul>
				</div>

				<!-- a group's members, read from WhatsApp when the screen opens -->
				<div v-if="isGroup" class="card">
					<p class="card-title flex items-baseline justify-between">
						Members
						<span
							v-if="members"
							class="text-sm font-normal tabular-nums text-wa-muted"
							>{{ members.member_count }}</span
						>
					</p>
					<p v-if="membersError" class="text-base text-wa-muted">{{ membersError }}</p>
					<p v-else-if="!members" class="text-base text-wa-muted">Loading…</p>
					<ul v-else class="flex flex-col">
						<li
							v-for="member in members.members"
							:key="member.number"
							class="flex items-center gap-3 py-2"
						>
							<span
								class="grid size-10 shrink-0 place-items-center rounded-full bg-wa-chip text-sm font-semibold text-wa-icon"
								aria-hidden="true"
								>{{ initials(member.name || member.number) }}</span
							>
							<span class="flex min-w-0 flex-1 flex-col">
								<span class="truncate text-base text-wa-text">{{
									member.name || phoneText(member.number)
								}}</span>
								<span v-if="member.name" class="text-sm text-wa-muted">{{
									phoneText(member.number)
								}}</span>
							</span>
							<span
								v-if="member.is_admin"
								class="shrink-0 rounded-md bg-wa-pill px-1.5 text-xs font-medium leading-5 text-wa-pill-ink"
								>Group admin</span
							>
						</li>
					</ul>
				</div>

				<!-- the same contact on our other WhatsApp numbers -->
				<div v-if="data.other_chats.length" class="card">
					<p class="card-title">Also writes to</p>
					<router-link
						v-for="other in data.other_chats"
						:key="other.name"
						:to="{ name: 'ChatThread', params: { name: other.name } }"
						class="-mx-2 flex items-center gap-3 rounded-lg px-2 py-2 hover:bg-wa-chip"
					>
						<LucideMessageCircle class="size-5 shrink-0 text-wa-green-deep" />
						<span class="flex min-w-0 flex-1 flex-col">
							<span class="truncate text-base text-wa-text">{{
								other.number_label
							}}</span>
							<span class="truncate text-sm text-wa-muted">{{
								other.last_message_preview
							}}</span>
						</span>
						<span class="shrink-0 text-xs text-wa-muted">{{
							chatTime(other.last_message_at)
						}}</span>
					</router-link>
				</div>

				<div class="card">
					<button
						type="button"
						class="flex w-full items-center gap-3"
						@click="openInConnect"
					>
						<LucideExternalLink class="size-5 shrink-0 text-wa-icon" />
						<span class="flex flex-col text-left">
							<span class="text-base text-wa-text">Open in Pranera Connect</span>
							<span class="text-sm text-wa-muted"
								>Assign, link a lead or deal, schedule messages</span
							>
						</span>
					</button>
				</div>
			</template>
		</div>
	</section>
</template>

<script setup>
// A chat's details, like WhatsApp's contact info: who it is, a call button, the lead or deal, the
// AI's tags, the latest photos and documents, a group's members and the contact's other chats.
import dayjs from "dayjs";
import { computed, ref, watch } from "vue";
import { useRouter } from "vue-router";
import { errorText, get } from "@/utils/api";
import { goBack } from "@/utils/back";
import { callHref, chatTime, contactNumber, phoneText, tagLabel } from "@/utils/chat";
import { openConnect } from "@/utils/connect";
import { initials, money } from "@/utils/format";

const router = useRouter();

const props = defineProps({ name: { type: String, required: true } });

const data = ref(null);
const error = ref("");
const members = ref(null);
const membersError = ref("");

const chat = computed(() => data.value?.chat || {});
const record = computed(() => data.value?.record || null);
const isGroup = computed(() => !!chat.value.is_group);
// a group saved without a name shows its WhatsApp id; WhatsApp's own group name reads better
const title = computed(() => {
	const t = chat.value.title || "";
	if (isGroup.value && t.endsWith("@g.us")) return members.value?.name || "WhatsApp group";
	return t;
});
const phone = computed(() => phoneText(contactNumber(chat.value)));
const callLink = computed(() => callHref(chat.value));
const recordLink = computed(() => {
	const r = record.value;
	if (!r || r.hidden) return null;
	return { name: r.doctype === "CRM Deal" ? "Deal" : "Lead", params: { name: r.name } };
});
const recordLine = computed(() => {
	const r = record.value;
	const parts = [];
	if (r.value) parts.push(money(r.value, r.currency || "INR"));
	if (r.owner_name) parts.push(r.owner_name);
	return parts.join(" · ") || r.name;
});

async function load() {
	data.value = null;
	error.value = "";
	members.value = null;
	membersError.value = "";
	try {
		data.value = await get("sales_one.api.chat.get_chat_info", { chat: props.name });
	} catch (e) {
		error.value = errorText(
			e,
			"The details couldn't be loaded. Check your connection and try again."
		);
		return;
	}
	if (isGroup.value) loadMembers();
}

// members come from WhatsApp (Periskope) live, so they load after the rest
async function loadMembers() {
	try {
		members.value = await get("periskope_connector.api.group_settings.info", {
			chat: props.name,
		});
	} catch (e) {
		membersError.value = errorText(e, "The members couldn't be read from WhatsApp.");
	}
}

function tagName(tag) {
	return tagLabel(tag) || "General";
}

function mediaUrl(message, thumb = false) {
	const url = `/api/method/periskope_connector.api.inbox.media?message=${encodeURIComponent(
		message
	)}`;
	return thumb ? `${url}&thumb=1` : url;
}

function docLine(doc) {
	const parts = [];
	if (doc.media_size) parts.push(sizeText(doc.media_size));
	parts.push(dayjs(doc.message_timestamp).format("D MMM YYYY"));
	return parts.join(" · ");
}

function sizeText(bytes) {
	if (bytes < 1024) return `${bytes} B`;
	if (bytes < 1024 * 1024) return `${Math.round(bytes / 1024)} kB`;
	return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}

function openInConnect() {
	openConnect(`/inbox/${encodeURIComponent(props.name)}`);
}

watch(() => props.name, load, { immediate: true });
</script>

<style scoped>
/* WhatsApp's info screen: white sections on grey, with a gap between them */
.card {
	@apply mt-2.5 bg-wa-panel px-4 py-3.5;
}
.card-title {
	@apply mb-2.5 text-sm font-medium text-wa-muted;
}
.action {
	@apply flex w-24 flex-col items-center gap-1.5 rounded-xl border border-wa-divider py-3 text-sm font-medium text-wa-text hover:bg-wa-chip;
}
</style>
