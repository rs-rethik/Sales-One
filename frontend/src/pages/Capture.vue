<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<!-- saved: what it created -->
		<PageBody v-if="result" width="sm">
			<section class="flex flex-col items-center gap-3 pt-6 text-center">
				<span
					class="grid size-14 place-items-center rounded-full bg-surface-green-2 text-ink-green-7"
				>
					<LucideCheck class="size-7" />
				</span>
				<h1 class="text-title font-semibold tracking-tight text-ink-gray-9">
					Saved for {{ result.record.title }}
				</h1>
				<p class="text-base text-ink-gray-6">{{ savedText }}</p>
				<p
					v-if="result.owner_name"
					class="rounded-field bg-surface-blue-1 px-3 py-2 text-sm text-ink-blue-8"
				>
					It belongs to {{ result.owner_name }}, so the follow-ups went to them.
				</p>
			</section>
			<SectionCard title="Follow-ups opened" :count="result.tasks.length">
				<div
					v-for="task in result.tasks"
					:key="task.name"
					class="flex items-center gap-3 border-t border-outline-gray-1 px-4 py-2.5 first:border-t-0"
				>
					<LucideCalendarClock class="size-4 shrink-0 text-ink-gray-5" />
					<span class="min-w-0 flex-1 text-base text-ink-gray-9">{{ task.title }}</span>
					<span
						class="shrink-0 text-sm"
						:class="task.priority === 'High' ? 'text-ink-red-7' : 'text-ink-gray-6'"
						>{{ dueText(task.due_date) }}</span
					>
				</div>
			</SectionCard>
			<div class="grid grid-cols-2 gap-2">
				<Button size="lg" class="btn-round" @click="reset">Capture another</Button>
				<Button variant="solid" size="lg" class="btn-round" @click="openRecord">
					Open {{ result.record.doctype === "CRM Deal" ? "deal" : "lead" }}
				</Button>
			</div>
		</PageBody>

		<template v-else>
			<PageBody
				title="Capture"
				subtitle="A walk-in, a visit, an event stall or a meeting."
				back="Back"
				width="sm"
			>
				<!-- 1. where -->
				<section class="flex flex-col gap-2.5" aria-labelledby="capture-where">
					<h2 id="capture-where" class="text-base font-semibold text-ink-gray-9">
						Where are you?
					</h2>
					<ChoicePills v-model="form.place_type" :options="places.place_types" />
					<ChoicePills
						v-if="form.place_type === 'Walk-in'"
						v-model="form.place"
						:options="places.locations"
					/>
					<template v-if="form.place_type === 'Event'">
						<ChoicePills
							v-if="places.events.length"
							v-model="form.sales_event"
							:options="places.events.map((e) => e.name)"
						/>
						<p v-else class="text-sm text-ink-amber-8">
							No event is set up. Ask your manager to add it in Sales Events.
						</p>
					</template>
				</section>

				<!-- 2. who -->
				<section class="flex flex-col gap-3" aria-labelledby="capture-who">
					<h2 id="capture-who" class="text-base font-semibold text-ink-gray-9">
						Who are they?
					</h2>
					<FormField v-slot="{ id }" label="Mobile number">
						<input
							:id="id"
							v-model="form.mobile_no"
							type="tel"
							inputmode="tel"
							autocomplete="off"
							class="field"
							placeholder="+91 98430 12345"
						/>
					</FormField>
					<p v-if="looking" class="text-sm text-ink-gray-6" aria-live="polite">
						Checking the number…
					</p>
					<div
						v-else-if="known"
						class="flex items-start gap-3 rounded-card bg-surface-blue-1 p-3.5"
						aria-live="polite"
					>
						<InitialsAvatar :name="known.title || known.owner_name" />
						<div class="flex min-w-0 flex-1 flex-col">
							<span class="truncate text-base font-medium text-ink-gray-9">{{
								known.title || "Known number"
							}}</span>
							<span class="text-sm text-ink-gray-7">{{ knownText }}</span>
						</div>
					</div>

					<template v-if="isNew">
						<div
							class="flex items-center gap-3 rounded-card border border-dashed border-outline-gray-3 p-3"
						>
							<img
								v-if="cardPreview"
								:src="cardPreview"
								alt="Business card"
								class="h-14 w-20 rounded-control object-cover"
							/>
							<LucideContact v-else class="size-6 shrink-0 text-ink-gray-5" />
							<div class="flex min-w-0 flex-1 flex-col">
								<span class="text-sm font-medium text-ink-gray-8">{{
									cardStatus
								}}</span>
								<span v-if="!places.can_read_cards" class="text-xs text-ink-gray-5"
									>The photo is kept; type the details.</span
								>
							</div>
							<label
								class="tap shrink-0 cursor-pointer rounded-control bg-surface-gray-2 px-3 py-1.5 text-sm font-medium text-ink-gray-8 hover:bg-surface-gray-3"
							>
								{{ cardPreview ? "Retake" : "Scan card" }}
								<input
									type="file"
									accept="image/*"
									capture="environment"
									class="sr-only"
									@change="onCard"
								/>
							</label>
						</div>
						<div class="grid grid-cols-2 gap-3">
							<FormField v-slot="{ id }" label="Name">
								<input
									:id="id"
									v-model="form.contact_name"
									type="text"
									class="field"
									autocomplete="off"
								/>
							</FormField>
							<FormField v-slot="{ id }" label="City">
								<input
									:id="id"
									v-model="form.city"
									type="text"
									class="field"
									autocomplete="off"
								/>
							</FormField>
							<FormField v-slot="{ id }" label="Company">
								<input
									:id="id"
									v-model="form.company_name"
									type="text"
									class="field"
									autocomplete="off"
								/>
							</FormField>
							<FormField v-slot="{ id }" label="Designation">
								<input
									:id="id"
									v-model="form.designation"
									type="text"
									class="field"
									autocomplete="off"
								/>
							</FormField>
							<FormField v-slot="{ id }" label="Email">
								<input
									:id="id"
									v-model="form.email"
									type="email"
									class="field"
									autocomplete="off"
								/>
							</FormField>
							<FormField v-slot="{ id }" label="GSTIN">
								<input
									:id="id"
									v-model="form.gstin"
									type="text"
									class="field uppercase"
									autocomplete="off"
								/>
							</FormField>
						</div>
					</template>
				</section>

				<!-- 3. products -->
				<CaptureProducts v-model="form.items" />

				<!-- 4. close -->
				<section class="flex flex-col gap-3" aria-labelledby="capture-close">
					<h2 id="capture-close" class="text-base font-semibold text-ink-gray-9">
						How did it go?
					</h2>
					<ChoicePills v-model="form.temperature" :options="['Hot', 'Warm', 'Cold']" />
					<FormField v-slot="{ id }" label="Notes">
						<textarea
							:id="id"
							v-model="form.notes"
							rows="3"
							class="field"
							placeholder="Requirement, samples given, competitor seen"
						/>
					</FormField>
					<FormField label="Next action">
						<div class="flex flex-wrap items-center gap-2">
							<ChoicePills
								v-model="form.next_action"
								:options="['Call', 'Mail', 'Visit']"
							/>
							<input
								v-model="form.next_action_date"
								type="date"
								:min="today"
								class="field !w-auto"
								aria-label="Next action date"
							/>
						</div>
					</FormField>
				</section>
			</PageBody>

			<footer class="safe-bottom shrink-0 border-t border-outline-gray-1 bg-surface-base">
				<div class="page-frame">
					<div class="page-col page-col-sm flex flex-col gap-2 py-3">
						<p v-if="error" role="alert" class="text-sm text-ink-red-7">{{ error }}</p>
						<p v-else-if="missing" class="text-sm text-ink-gray-6">{{ missing }}</p>
						<Button
							variant="solid"
							size="lg"
							class="w-full btn-lg"
							:disabled="!!missing"
							:loading="saving"
							@click="save"
						>
							Save capture
						</Button>
					</div>
				</div>
			</footer>
		</template>
	</div>
</template>

<script setup>
import { Button } from "frappe-ui";
import dayjs from "dayjs";
import { computed, reactive, ref, watch } from "vue";
import { useRouter } from "vue-router";
import CaptureProducts from "@/components/CaptureProducts.vue";
import ChoicePills from "@/components/ChoicePills.vue";
import FormField from "@/components/FormField.vue";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import PageBody from "@/components/PageBody.vue";
import SectionCard from "@/components/SectionCard.vue";
import { errorText, get, post } from "@/utils/api";
import { dueText } from "@/utils/format";
import { locate, newClientId } from "@/utils/location";
import { shrinkPhoto, uploadPrivate } from "@/utils/upload";

const router = useRouter();
const today = dayjs().format("YYYY-MM-DD");
const PLACE_KEY = "sales_one.capture.place";

const places = reactive({ place_types: [], locations: [], events: [], can_read_cards: false });
const form = reactive(blank());
const known = ref(null);
const looking = ref(false);
const cardPreview = ref("");
const cardStatus = ref("Scan the business card to fill the details");
const saving = ref(false);
const error = ref("");
const result = ref(null);
let clientId = newClientId();
let lookupTimer = null;

function blank() {
	const last = remembered();
	return {
		place_type: last.place_type || "Walk-in",
		place: last.place || "",
		sales_event: last.sales_event || "",
		latitude: null,
		longitude: null,
		mobile_no: "",
		contact_name: "",
		company_name: "",
		designation: "",
		email: "",
		city: "",
		gstin: "",
		card_photo: "",
		items: [],
		temperature: "",
		notes: "",
		next_action: "Call",
		next_action_date: dayjs().add(1, "day").format("YYYY-MM-DD"),
	};
}

function remembered() {
	try {
		return JSON.parse(localStorage.getItem(PLACE_KEY) || "{}");
	} catch {
		return {};
	}
}

const digits = computed(() => form.mobile_no.replace(/\D/g, ""));
const isNew = computed(() => digits.value.length >= 10 && !looking.value && !known.value);
const knownText = computed(() => {
	const k = known.value;
	if (k.kind === "contact") return `Contact of ${k.organization}. A new deal opens on it.`;
	// a record outside my scope: who has it, nothing more; the meeting reaches them as a task
	if (k.restricted)
		return `Already a ${k.kind} with ${
			k.owner_name || "another Sales Person"
		}. Your notes go to them.`;
	const what = k.kind === "deal" ? "Open deal" : "Open lead";
	const owner = k.owner_name ? ` · ${k.owner_name}` : "";
	return `${what} · ${k.status}${owner}. This meeting is added to it.`;
});
const savedText = computed(() => {
	const r = result.value;
	const kind = r.record.doctype === "CRM Deal" ? "deal" : "lead";
	if (r.matched_by === "new") return "A new lead was created.";
	if (r.matched_by === "contact") return "A new deal was opened on their organisation.";
	return `Added to the open ${kind}${r.won ? ", now won" : ""}.`;
});

const missing = computed(() => {
	if (!form.place_type) return "Pick where you are.";
	if (form.place_type === "Walk-in" && !form.place) return "Pick the walk-in location.";
	if (form.place_type === "Event" && !form.sales_event) return "Pick the event.";
	if (digits.value.length < 10) return "Type the 10-digit mobile number.";
	if (isNew.value && !form.contact_name.trim()) return "Type their name.";
	if (isNew.value && !form.city.trim()) return "Type their city.";
	const line = form.items.find(
		(l) =>
			!l.want || (["Bulk Enquiry", "Confirmed Order"].includes(l.want) && !l.required_date)
	);
	if (line)
		return `${line.item_name}: ${
			line.want ? "add the date they need it by" : "mark what they want"
		}.`;
	if (!form.temperature) return "Mark it Hot, Warm or Cold.";
	if (!form.next_action || !form.next_action_date) return "Pick the next action and its date.";
	return "";
});

watch(digits, (value) => {
	clearTimeout(lookupTimer);
	known.value = null;
	if (value.length < 10) return;
	looking.value = true;
	lookupTimer = setTimeout(async () => {
		try {
			const found = await get("sales_one.api.capture.lookup", { mobile: value });
			known.value = found.kind === "new" ? null : found;
		} catch {
			known.value = null;
		} finally {
			looking.value = false;
		}
	}, 300);
});

async function onCard(event) {
	const file = event.target.files?.[0];
	event.target.value = "";
	if (!file) return;
	cardPreview.value = URL.createObjectURL(file);
	cardStatus.value = "Uploading the card…";
	try {
		form.card_photo = await uploadPrivate(await shrinkPhoto(file), "business-card.jpg");
		if (!places.can_read_cards) {
			cardStatus.value = "Card photo added";
			return;
		}
		cardStatus.value = "Reading the card…";
		const fields = await post("sales_one.api.capture.read_card", {
			file_url: form.card_photo,
		});
		fill(fields);
		cardStatus.value = "Card read. Check the details below.";
	} catch (e) {
		cardStatus.value = errorText(e, "The card couldn't be read. Type the details.");
	}
}

function fill(fields) {
	const map = {
		name: "contact_name",
		company: "company_name",
		designation: "designation",
		email: "email",
		city: "city",
		gstin: "gstin",
	};
	for (const [from, to] of Object.entries(map)) if (fields[from]) form[to] = fields[from];
	if (fields.mobile && digits.value.length < 10) form.mobile_no = fields.mobile;
}

async function save() {
	if (missing.value || saving.value) return;
	saving.value = true;
	error.value = "";
	try {
		localStorage.setItem(
			PLACE_KEY,
			JSON.stringify({
				place_type: form.place_type,
				place: form.place,
				sales_event: form.sales_event,
			})
		);
	} catch {
		/* a private window: the place just isn't remembered */
	}
	try {
		const values = {
			...form,
			items: form.items.map(({ item_code, colour, qty, uom, want, required_date }) => ({
				item_code,
				colour,
				qty,
				uom,
				want,
				required_date,
			})),
		};
		result.value = await post("sales_one.api.capture.save_capture", {
			values,
			client_id: clientId,
		});
	} catch (e) {
		error.value = errorText(
			e,
			"The capture wasn't saved. Check your connection and try again."
		);
	} finally {
		saving.value = false;
	}
}

function reset() {
	Object.assign(form, blank());
	known.value = null;
	cardPreview.value = "";
	cardStatus.value = "Scan the business card to fill the details";
	result.value = null;
	clientId = newClientId();
	where();
}

function openRecord() {
	const { doctype, name } = result.value.record;
	router.push({ name: doctype === "CRM Deal" ? "Deal" : "Lead", params: { name } });
}

// Where the meeting happened, quietly: the capture saves without it.
function where() {
	locate({ timeout: 10000 })
		.then((spot) =>
			Object.assign(form, { latitude: spot.latitude, longitude: spot.longitude })
		)
		.catch(() => {});
}

get("sales_one.api.capture.get_places")
	.then((value) => Object.assign(places, value))
	.catch((e) => (error.value = errorText(e, "The form couldn't load. Check your connection.")));
where();
</script>
