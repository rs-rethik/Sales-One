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
				:width="isRoomy ? 'lg' : 'sm'"
			>
				<div class="form-page">
					<div class="form-columns form-even">
						<div>
							<!-- 1. where -->
							<section
								class="desk-card !gap-2.5 md:!p-5"
								aria-labelledby="capture-where"
							>
								<h2
									id="capture-where"
									class="text-base font-semibold text-ink-gray-9"
								>
									Where are you?
								</h2>
								<ChoicePills
									v-model="form.place_type"
									:options="places.place_types"
								/>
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
										No event is set up. Ask your manager to add it in Sales
										Events.
									</p>
								</template>
							</section>

							<!-- 2. who -->
							<section
								class="desk-card !gap-3 md:!p-5"
								aria-labelledby="capture-who"
							>
								<h2
									id="capture-who"
									class="text-base font-semibold text-ink-gray-9"
								>
									Who are they?
								</h2>
								<FormField v-slot="{ id }" label="Mobile number">
									<MobileInput :id="id" v-model="form.mobile_no" />
								</FormField>
								<p
									v-if="looking"
									class="text-sm text-ink-gray-6"
									aria-live="polite"
								>
									Checking the number…
								</p>
								<div
									v-else-if="known"
									class="flex items-start gap-3 rounded-card bg-surface-blue-1 p-3.5"
									aria-live="polite"
								>
									<InitialsAvatar :name="known.title || known.owner_name" />
									<div class="flex min-w-0 flex-1 flex-col">
										<span
											class="truncate text-base font-medium text-ink-gray-9"
											>{{ known.title || "Known number" }}</span
										>
										<span class="text-sm text-ink-gray-7">{{
											knownText
										}}</span>
									</div>
								</div>
								<!-- only where the site makes it mandatory on a deal -->
								<FormField
									v-if="asksClosing"
									v-slot="{ id }"
									label="Expected closing date"
								>
									<DateField
										:id="id"
										v-model="form.expected_closure_date"
										:min="today"
										label="Expected closing date"
									/>
								</FormField>

								<template v-if="isNew">
									<div class="flex flex-col gap-1.5">
										<PhotoUpload
											:key="cardKey"
											v-model="form.card_photo"
											compact
											file-name="business-card.jpg"
											prompt="Scan the business card"
											action="Scan card"
											replace-label="Retake"
											alt="Business card"
											:icon="LucideContact"
											@uploaded="readCard"
											@removed="cardStatus = ''"
										/>
										<!-- reading the card is a step of its own: an upload that worked can still be unreadable -->
										<p
											v-if="cardStatus"
											class="flex items-center gap-1.5 px-1 text-sm"
											:class="
												cardRead === false
													? 'text-ink-amber-8'
													: 'text-ink-gray-7'
											"
											aria-live="polite"
										>
											<LucideLoaderCircle
												v-if="cardRead === null"
												class="size-4 shrink-0 animate-spin"
											/>
											<LucideSparkles
												v-else-if="cardRead"
												class="size-4 shrink-0"
											/>
											<LucideCircleAlert v-else class="size-4 shrink-0" />
											{{ cardStatus }}
										</p>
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
											<CompanyInput
												:id="id"
												v-model="form.company_name"
												:locked="companyFromGst"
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
											<EmailInput :id="id" v-model="form.email" />
										</FormField>
										<!-- typed or read from the card: the GST name replaces the company -->
										<GstinField
											v-model="form.gstin"
											class="col-span-2"
											@found="onGstFound"
										/>
									</div>
								</template>
							</section>
						</div>
						<div>
							<!-- 3. products -->
							<FormCard><CaptureProducts v-model="form.items" /></FormCard>

							<!-- 4. close -->
							<section
								class="desk-card !gap-3 md:!p-5"
								aria-labelledby="capture-close"
							>
								<h2
									id="capture-close"
									class="text-base font-semibold text-ink-gray-9"
								>
									How did it go?
								</h2>
								<ChoicePills
									v-model="form.temperature"
									:options="['Hot', 'Warm', 'Cold']"
								/>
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
										<DateField
											v-model="form.next_action_date"
											:min="today"
											class="!w-48"
											label="Next action date"
										/>
									</div>
								</FormField>
							</section>
						</div>
					</div>
				</div>
			</PageBody>

			<FormFooter
				label="Save capture"
				wide
				:note="missing"
				:error="error"
				:disabled="!!missing"
				:loading="saving"
				@submit="save"
			/>
		</template>
	</div>
</template>

<script setup>
import { Button } from "frappe-ui";
import dayjs from "dayjs";
import { computed, reactive, ref, watch } from "vue";
import { useRouter } from "vue-router";
import DateField from "@/components/DateField.vue";
import CaptureProducts from "@/components/CaptureProducts.vue";
import ChoicePills from "@/components/ChoicePills.vue";
import EmailInput from "@/components/EmailInput.vue";
import FormCard from "@/components/FormCard.vue";
import FormField from "@/components/FormField.vue";
import FormFooter from "@/components/FormFooter.vue";
import CompanyInput from "@/components/CompanyInput.vue";
import GstinField from "@/components/GstinField.vue";
import MobileInput from "@/components/MobileInput.vue";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import PageBody from "@/components/PageBody.vue";
import PhotoUpload from "@/components/PhotoUpload.vue";
import LucideContact from "~icons/lucide/contact";
import SectionCard from "@/components/SectionCard.vue";
import { emailProblem } from "@/utils/email";
import { mobileComplete, mobileFromText } from "@/utils/phone";
import { isRoomy } from "@/desktop";
import { errorText, get, post } from "@/utils/api";
import { dueText } from "@/utils/format";
import { locate, newClientId } from "@/utils/location";

const router = useRouter();
const today = dayjs().format("YYYY-MM-DD");
const PLACE_KEY = "sales_one.capture.place";

const places = reactive({
	place_types: [],
	locations: [],
	events: [],
	can_read_cards: false,
	needs_closing_date: false,
});
const form = reactive(blank());
const known = ref(null);
const looking = ref(false);
// what reading the card says: null while it reads, true once read, false when it couldn't
const cardStatus = ref("");
const cardRead = ref(null);
// the company name came from the GSTIN: the Company field is locked until the GSTIN changes
const companyFromGst = ref(false);
// a new capture starts a fresh photo box
const cardKey = ref(0);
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
		expected_closure_date: "",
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

// every digit, the code too: the server matches a number on its last 10
const digits = computed(() => form.mobile_no.replace(/\D/g, ""));
// enough digits for the country (10 for India)
const complete = computed(() => mobileComplete(form.mobile_no));
const isNew = computed(() => complete.value && !looking.value && !known.value);
const asksClosing = computed(() => places.needs_closing_date && known.value?.kind === "contact");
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
	if (!complete.value) return "Type the mobile number: 10 digits for India.";
	if (isNew.value && !form.contact_name.trim()) return "Type their name.";
	if (isNew.value && !form.city.trim()) return "Type their city.";
	if (asksClosing.value && !form.expected_closure_date) return "Pick the expected closing date.";
	if (emailProblem(form.email)) return "Fix the email address, or leave it empty.";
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
	if (!complete.value) return;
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

// The card is up (PhotoUpload): read it, where the site can, to fill the details.
async function readCard(fileUrl) {
	if (!places.can_read_cards) return;
	cardRead.value = null;
	cardStatus.value = "Reading the card…";
	try {
		fill(await post("sales_one.api.capture.read_card", { file_url: fileUrl }));
		cardRead.value = true;
		cardStatus.value = "Card read. Check the details below.";
	} catch (e) {
		cardRead.value = false;
		cardStatus.value = errorText(
			e,
			"The card couldn't be read. The photo is kept; type the details."
		);
	}
}

// GstinField: the GSTIN's company name replaces what was typed, and its city too; a customer's
// contact fills an empty name and email. null opens the Company field again.
function onGstFound(result) {
	companyFromGst.value = Boolean(result);
	if (!result) return;
	form.company_name = result.organization;
	if (result.city) form.city = result.city;
	if (result.contact) {
		if (!form.contact_name.trim()) form.contact_name = result.contact.name;
		if (!form.email.trim()) form.email = result.contact.email;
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
	// a company name from the GSTIN stays; the card's own GSTIN may still replace it below
	if (companyFromGst.value) delete map.company;
	for (const [from, to] of Object.entries(map)) if (fields[from]) form[to] = fields[from];
	if (fields.mobile && !complete.value) form.mobile_no = mobileFromText(fields.mobile);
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
	cardStatus.value = "";
	cardKey.value += 1;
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
