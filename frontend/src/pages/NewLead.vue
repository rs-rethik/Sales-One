<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<PageBody
			title="New lead"
			subtitle="Someone you will follow up"
			back="Back"
			:width="isRoomy ? 'lg' : 'sm'"
		>
			<div class="form-page flex flex-col gap-4">
				<!-- a visiting card: read where the site has Sales One's AI key; its details fill empty fields -->
				<div v-if="formOptions.can_read_cards" class="flex flex-col gap-1.5">
					<PhotoUpload
						:key="cardKey"
						v-model="cardPhoto"
						compact
						file-name="visiting-card.jpg"
						prompt="Scan a visiting card"
						action="Scan card"
						replace-label="Retake"
						alt="Visiting card"
						:icon="LucideContact"
						@uploaded="readCard"
						@removed="removeCard"
					/>
					<!-- the back often has what the front lacks (a GSTIN, an address): it fills only empty fields -->
					<PhotoUpload
						v-if="cardPhoto && (cardBack || cardRead !== null)"
						:key="`back-${cardKey}`"
						v-model="cardBack"
						compact
						file-name="visiting-card-back.jpg"
						prompt="Back of the card · optional"
						action="Scan the other side"
						replace-label="Retake"
						alt="Back of the visiting card"
						:icon="LucideContact"
						@uploaded="readCard"
					/>
					<!-- reading is a step of its own: an upload that worked can still be unreadable -->
					<p
						v-if="cardStatus"
						class="flex items-center gap-1.5 px-1 text-sm"
						:class="cardRead === false ? 'text-ink-amber-8' : 'text-ink-gray-7'"
						aria-live="polite"
					>
						<LucideLoaderCircle
							v-if="cardRead === null"
							class="size-4 shrink-0 animate-spin"
						/>
						<LucideSparkles v-else-if="cardRead" class="size-4 shrink-0" />
						<LucideCircleAlert v-else class="size-4 shrink-0" />
						{{ cardStatus }}
					</p>
				</div>
				<div class="form-columns">
					<div>
						<FormCard ref="person" title="Contact">
							<FormField v-slot="{ id }" label="Mobile" :hint="mobileHint">
								<MobileInput :id="id" v-model="form.mobile_no" />
							</FormField>
							<ExistingRecord
								v-if="found"
								:found="found"
								:new-lead-allowed="!blocked"
								@deal="
									router.push({
										name: 'NewDeal',
										query: {
											organization: found.organization,
											mobile: form.mobile_no,
										},
									})
								"
							/>
							<!-- the number is on one or more ERPNext customers: their details fill the form -->
							<section v-if="customers.length && !found" class="panel flex flex-col">
								<p class="px-4 pb-1 pt-3 text-sm font-medium text-ink-gray-6">
									{{
										customers.length === 1
											? "Found in customers"
											: `On ${customers.length} customers — pick one`
									}}
								</p>
								<button
									v-for="row in customers"
									:key="row.customer"
									type="button"
									class="flex items-center gap-3 border-t border-outline-gray-1 px-4 py-2.5 text-left first-of-type:border-t-0 hover:bg-surface-gray-1 active:bg-surface-gray-2"
									:aria-pressed="chosen === row.customer"
									@click="fill(row)"
								>
									<InitialsAvatar :name="row.organization" size="sm" />
									<span class="flex min-w-0 flex-1 flex-col">
										<span class="truncate text-base text-ink-gray-9">{{
											row.organization
										}}</span>
										<span class="truncate text-sm text-ink-gray-6">{{
											[row.first_name, row.city, row.email]
												.filter(Boolean)
												.join(" · ") || "No other details saved"
										}}</span>
									</span>
									<LucideCheck
										v-if="chosen === row.customer"
										class="size-5 shrink-0 text-brand-ink"
									/>
								</button>
							</section>
							<div class="grid gap-4 md:grid-cols-2">
								<FormField v-slot="{ id }" label="Name">
									<input
										:id="id"
										v-model="form.first_name"
										type="text"
										class="field"
										placeholder="Senthil Kumar"
									/>
								</FormField>
								<FormField v-slot="{ id }" label="Job title · optional">
									<input
										:id="id"
										v-model="form.job_title"
										type="text"
										class="field"
										placeholder="Purchase Manager"
									/>
								</FormField>
								<FormField v-slot="{ id }" label="Email" class="md:col-span-2">
									<EmailInput :id="id" v-model="form.email" />
								</FormField>
							</div>
						</FormCard>
						<FormCard title="Company">
							<div class="grid gap-4 md:grid-cols-2">
								<!-- the GST name replaces what was typed: the lead carries the registered name -->
								<GstinField v-model="form.gstin" @found="onGstFound" />
								<FormField v-slot="{ id }" label="Company">
									<CompanyInput
										:id="id"
										v-model="form.organization"
										:locked="companyFromGst"
										placeholder="Velan Fabrics"
									/>
								</FormField>
								<!-- as the visitor app's gate asks: the state, then a city from its list or typed -->
								<div class="grid grid-cols-2 gap-3 md:col-span-2 md:gap-4">
									<FormField v-slot="{ id }" label="State">
										<SelectField
											:id="id"
											:model-value="form.state"
											:options="formOptions.places.states"
											@update:model-value="pickState"
											label="State"
											placeholder="Pick the state"
										/>
									</FormField>
									<FormField v-slot="{ id }" label="City">
										<SelectField
											:id="id"
											v-model="form.city"
											:options="cityOptions"
											label="City"
											placeholder="Pick the city"
											allow-custom
										/>
									</FormField>
								</div>
							</div>
						</FormCard>
					</div>
					<div>
						<FormCard title="Lead">
							<!-- CRM Lead's own Lead Temperature, required on every lead -->
							<FormField v-slot="{ id }" label="Lead temperature">
								<ChoicePills
									:id="id"
									v-model="form.lead_temperature"
									:options="['Hot', 'Warm', 'Cold']"
									aria-label="Lead temperature"
								/>
							</FormField>
							<FormField v-slot="{ id }" label="Source">
								<SelectField
									:id="id"
									v-model="form.source"
									:options="formOptions.sources"
									label="Source"
									placeholder="Not known"
									allow-empty
								/>
							</FormField>
							<!-- met at an exhibition: the current event from Sales One Settings, locked for now -->
							<FormField
								v-if="atEvent"
								v-slot="{ id }"
								label="Exhibition / Event name"
								hint="Set by the office for the current event."
							>
								<LockedText
									:id="id"
									:text="formOptions.event.name || 'Not set yet'"
								/>
							</FormField>
						</FormCard>
						<FormCard>
							<CaptureProducts v-model="items" simple />
						</FormCard>
					</div>
				</div>
			</div>
		</PageBody>
		<FormFooter
			label="Save lead"
			wide
			:note="
				!form.lead_temperature
					? 'Pick the lead temperature: Hot, Warm or Cold.'
					: ratesMissing
					? 'Type the rate for every product.'
					: boot.has_sales_person
					? 'The lead is yours; it shows on your pipeline.'
					: 'The lead goes to the Territory Manager of its city.'
			"
			:error="error"
			:loading="saving"
			:disabled="!ready || blocked"
			@submit="save"
		/>
	</div>
</template>

<script setup>
import { computed, onMounted, reactive, ref, watch } from "vue";
import { useRouter } from "vue-router";
import CaptureProducts from "@/components/CaptureProducts.vue";
import ChoicePills from "@/components/ChoicePills.vue";
import CompanyInput from "@/components/CompanyInput.vue";
import ExistingRecord from "@/components/ExistingRecord.vue";
import EmailInput from "@/components/EmailInput.vue";
import FormCard from "@/components/FormCard.vue";
import FormField from "@/components/FormField.vue";
import FormFooter from "@/components/FormFooter.vue";
import GstinField from "@/components/GstinField.vue";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import LockedText from "@/components/LockedText.vue";
import MobileInput from "@/components/MobileInput.vue";
import PageBody from "@/components/PageBody.vue";
import PhotoUpload from "@/components/PhotoUpload.vue";
import LucideContact from "~icons/lucide/contact";
import SelectField from "@/components/SelectField.vue";
import { boot } from "@/boot";
import { isDesktop, isRoomy } from "@/desktop";
import { refreshCounts } from "@/ui";
import { toast } from "@/utils/toast";
import { errorText, get, post } from "@/utils/api";
import { formOptions, loadFormOptions } from "@/utils/options";
import { emailProblem } from "@/utils/email";
import { locate } from "@/utils/location";
import { mobileComplete, mobileFromText } from "@/utils/phone";

const FILLED = ["first_name", "organization", "city", "email", "source"];
const router = useRouter();
// Where the lead is made: the phone's position is asked for when the form opens and kept on the lead
// (no screen shows it). A phone that gives none still saves the lead.
const POSITION_WAIT_MS = 3000;
const located = locate().catch(() => null);
const position = () =>
	Promise.race([located, new Promise((resolve) => setTimeout(resolve, POSITION_WAIT_MS, null))]);
const form = reactive({
	mobile_no: "",
	first_name: "",
	job_title: "",
	lead_temperature: "",
	organization: "",
	gstin: "",
	state: "",
	city: "",
	email: "",
	source: "",
});
const items = ref([]);
// the visiting card: its photo, and what reading it says (null while it reads, then true or false)
const cardPhoto = ref("");
const cardBack = ref("");
const cardStatus = ref("");
const cardRead = ref(null);
const cardKey = ref(0);
// the state's cities, from CRM Territory as the visitor app lists them; none: the city is typed
const cityOptions = computed(() => formOptions.places.cities[form.state] || []);
// the company name came from the GSTIN: the Company field is locked until the GSTIN changes
const companyFromGst = ref(false);
const found = ref(null);
const customers = ref([]);
const chosen = ref("");
const looking = ref(false);
const saving = ref(false);
const error = ref("");
// what the lookup put in each field, so a different number can take it out again
let filled = {};
let timer = null;
let latest = 0;

// enough digits for the country (10 for India): the number is looked up and can be saved
const complete = computed(() => mobileComplete(form.mobile_no));
// every product needs the rate the salesperson quotes (before tax)
const ratesMissing = computed(() => items.value.some((line) => line.rate == null));
const ready = computed(
	() =>
		complete.value &&
		form.first_name.trim() &&
		!emailProblem(form.email) &&
		!ratesMissing.value &&
		Boolean(form.lead_temperature)
);
// the source Exhibition/Event asks which event; the site's current one is filled in
const atEvent = computed(
	() => Boolean(formOptions.event) && form.source === formOptions.event.source
);
// an open deal (or a contact of a CRM organisation) has the number: saving makes nothing. An open
// lead with the number is only a warning: a new lead can still be saved (sales_one/create.py).
const blocked = computed(() => Boolean(found.value) && found.value.kind !== "lead");
const mobileHint = computed(() => {
	if (!complete.value) return "";
	if (looking.value) return "Looking up the number…";
	if (!found.value && !customers.value.length)
		return "Not in the CRM or your customers: a new person.";
	return "";
});

watch(
	() => form.mobile_no,
	() => {
		clearTimeout(timer);
		const ticket = ++latest;
		if (!complete.value) {
			reset();
			return;
		}
		timer = setTimeout(async () => {
			looking.value = true;
			try {
				const result = await get("sales_one.api.create.lookup_mobile", {
					mobile: form.mobile_no,
				});
				if (ticket !== latest) return;
				reset();
				found.value = result.existing;
				customers.value = result.customers;
				if (result.customers.length === 1) fill(result.customers[0]);
			} catch {
				if (ticket === latest) reset();
			} finally {
				if (ticket === latest) looking.value = false;
			}
		}, 400);
	}
);

// Put the customer's details in the fields the salesperson hasn't typed in.
function fill(row) {
	clearFilled();
	chosen.value = row.customer;
	const values = {
		first_name: row.first_name,
		organization: row.organization,
		city: row.city,
		email: row.email,
		source: formOptions.sources.includes("Existing Customer") ? "Existing Customer" : "",
	};
	for (const key of FILLED) {
		if (!form[key] && values[key]) {
			form[key] = values[key];
			filled[key] = values[key];
		}
	}
}

function clearFilled() {
	for (const [key, value] of Object.entries(filled))
		if (form[key] === value && !(key === "organization" && companyFromGst.value))
			form[key] = "";
	filled = {};
}

// no front, no back: removing the front starts the card over
function removeCard() {
	cardBack.value = "";
	cardStatus.value = "";
}

// A side of the card is up (PhotoUpload): read it and put what it says in the fields still empty.
async function readCard(fileUrl) {
	cardRead.value = null;
	cardStatus.value = "Reading the card…";
	try {
		const fields = await post("sales_one.api.capture.read_card", { file_url: fileUrl });
		const values = {
			first_name: fields.name,
			job_title: fields.designation,
			email: fields.email,
			city: fields.city,
			gstin: fields.gstin,
			// a company name from the GSTIN stays
			organization: companyFromGst.value ? "" : fields.company,
		};
		let filledAny = false;
		for (const [key, value] of Object.entries(values)) {
			if (value && !String(form[key] || "").trim()) {
				form[key] = value;
				filledAny = true;
			}
		}
		if (fields.mobile && !complete.value) {
			form.mobile_no = mobileFromText(fields.mobile);
			filledAny = true;
		}
		cardRead.value = filledAny;
		cardStatus.value = filledAny
			? "Card read. Check the details below."
			: "Nothing new on the card: the fields were already filled, or it couldn't be read. Type the details.";
	} catch (e) {
		cardRead.value = false;
		cardStatus.value = errorText(e, "The card couldn't be read. Type the details.");
	}
}

// GstinField: the GSTIN's company name replaces what was typed, and its state and city too (a
// customer's own, else the GST address's); a customer's contact fills an empty name and email.
// null opens the Company field again.
function onGstFound(result) {
	companyFromGst.value = Boolean(result);
	if (!result) return;
	form.organization = result.organization;
	if (result.state) form.state = result.state;
	if (result.city) form.city = result.city;
	if (result.contact) {
		if (!form.first_name.trim()) form.first_name = result.contact.name;
		if (!form.email.trim()) form.email = result.contact.email;
	}
}

// a city of another state isn't one of this state's: picking a new state clears it
function pickState(state) {
	const cities = formOptions.places.cities[state] || [];
	if (state !== form.state && form.city && !cities.includes(form.city)) form.city = "";
	form.state = state;
}

function reset() {
	clearFilled();
	found.value = null;
	customers.value = [];
	chosen.value = "";
}

async function save() {
	saving.value = true;
	error.value = "";
	try {
		const result = await post("sales_one.api.create.create_lead", {
			values: {
				...form,
				position: await position(),
				// kept on the lead for reference
				card_photos: [cardPhoto.value, cardBack.value].filter(Boolean),
				items: items.value.map((line) => ({
					item_code: line.item_code,
					qty: line.qty || 0,
					rate: line.rate,
				})),
			},
		});
		if (result.existing) {
			found.value = result.existing;
			return;
		}
		refreshCounts();
		// not a Sales Person: the territory gave the lead to its Territory Manager, whom it now belongs to
		if (!result.can_open) {
			toast.success(`Lead saved and given to ${result.owner_name}`);
			router.replace({ name: "Pipeline" });
			return;
		}
		router.replace({ name: "Lead", params: { name: result.name } });
	} catch (e) {
		error.value = errorText(e, "The lead couldn't be saved. Try again.");
	} finally {
		saving.value = false;
	}
}

// a laptop has a keyboard: typing starts in the first box. On a phone it would cover the form.
const person = ref(null);
onMounted(() => isDesktop.value && person.value.$el.querySelector("input")?.focus());

// the home state first (Visitor Settings), as most leads are local
loadFormOptions()
	.then(() => {
		if (!form.state) form.state = formOptions.places.home_state || "";
	})
	.catch(() => {});
</script>
