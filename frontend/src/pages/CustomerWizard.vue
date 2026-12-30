<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<PageBody :title="title" :subtitle="subtitle" back="Back" :width="isRoomy ? 'lg' : 'sm'">
			<div v-if="loading" class="flex flex-col gap-3" aria-busy="true">
				<div class="h-24 animate-pulse rounded-card bg-surface-gray-2" />
				<div class="h-40 animate-pulse rounded-card bg-surface-gray-2" />
			</div>
			<div v-else-if="loadError" class="panel flex flex-col items-start gap-3 p-5">
				<p class="text-base text-ink-gray-8">{{ loadError }}</p>
				<Button @click="load">Try again</Button>
			</div>

			<!-- the customer was made or found, but something needs a word from the salesperson -->
			<section v-else-if="followUp" class="panel flex max-w-xl flex-col gap-3 p-4">
				<template v-if="followUp.type === 'duplicate'">
					<p class="text-base text-ink-gray-9">
						A customer named <b>{{ followUp.existing }}</b> already exists. Use it for
						this deal?
					</p>
					<div class="flex gap-2">
						<Button size="lg" class="flex-1 btn-round" @click="followUp = null"
							>Change details</Button
						>
						<Button
							variant="solid"
							size="lg"
							class="flex-1 btn-round"
							:loading="saving"
							@click="setUpCustomer(true)"
						>
							Use {{ followUp.existing }}
						</Button>
					</div>
				</template>
				<template v-else>
					<p class="text-base text-ink-gray-9">
						The deal was made, but the customer couldn't be set up:
					</p>
					<p class="rounded-field bg-surface-red-1 px-3 py-2 text-sm text-ink-red-8">
						{{ followUp.message }}
					</p>
					<div class="flex gap-2">
						<Button
							size="lg"
							class="flex-1 btn-round"
							@click="openDeal(madeDeal, false, forLead)"
							>Open the deal</Button
						>
						<Button
							variant="solid"
							size="lg"
							class="flex-1 btn-round"
							@click="followUp = null"
							>Fix and try again</Button
						>
					</div>
				</template>
			</section>

			<div v-else-if="ready" class="form-page">
				<div class="form-columns">
					<div>
						<!-- who it is for: a customer there is, or a new one -->
						<FormCard>
							<h2 class="text-base font-semibold text-ink-gray-9">Customer</h2>
							<p v-if="loadingMatches" class="text-sm text-ink-gray-6">
								Looking for customers this may already be…
							</p>
							<section
								v-if="gstin.existing.length"
								class="flex flex-col overflow-hidden rounded-card border border-outline-gray-2"
								role="radiogroup"
								aria-label="Which customer"
							>
								<p class="bg-surface-gray-1 px-4 py-2 text-sm text-ink-gray-7">
									{{
										gstin.checked
											? "This GSTIN is already a customer"
											: "This may already be a customer"
									}}
								</p>
								<button
									v-for="row in gstin.existing"
									:key="row.customer"
									type="button"
									role="radio"
									:aria-checked="gstin.customer === row.customer"
									class="flex items-center gap-3 border-t border-outline-gray-1 px-4 py-2.5 text-left hover:bg-surface-gray-1"
									:class="gstin.customer === row.customer && 'bg-brand-soft'"
									@click="chooseCustomer(row.customer)"
								>
									<InitialsAvatar :name="row.customer_name" size="sm" />
									<span class="flex min-w-0 flex-1 flex-col">
										<span class="truncate text-base text-ink-gray-9">{{
											row.customer_name
										}}</span>
										<span class="truncate text-sm text-ink-gray-6">{{
											summary(row)
										}}</span>
									</span>
									<LucideCheck
										v-if="gstin.customer === row.customer"
										class="size-5 shrink-0 text-brand-ink"
									/>
								</button>
								<button
									v-if="!gstin.checked"
									type="button"
									role="radio"
									:aria-checked="gstin.newCustomer"
									class="flex items-center gap-3 border-t border-outline-gray-1 px-4 py-2.5 text-left hover:bg-surface-gray-1"
									:class="gstin.newCustomer && 'bg-brand-soft'"
									@click="chooseCustomer('')"
								>
									<span
										class="grid size-8 place-items-center rounded-full bg-surface-gray-2"
									>
										<LucidePlus class="size-4 text-ink-gray-6" />
									</span>
									<span class="flex-1 text-base text-ink-gray-9"
										>None of these: a new customer</span
									>
									<LucideCheck
										v-if="gstin.newCustomer"
										class="size-5 shrink-0 text-brand-ink"
									/>
								</button>
							</section>

							<template v-if="asksKind">
								<div
									class="flex flex-wrap gap-2"
									role="radiogroup"
									aria-label="What kind of customer"
								>
									<button
										v-for="option in kinds"
										:key="option.value"
										type="button"
										role="radio"
										:aria-checked="kind === option.value"
										class="tap min-h-9 rounded-full border px-3.5 py-1.5 text-sm font-medium transition-colors"
										:class="
											kind === option.value
												? 'border-brand bg-brand-soft text-brand-ink'
												: 'border-outline-gray-2 bg-surface-base text-ink-gray-7 hover:bg-surface-gray-2'
										"
										@click="setKind(option.value)"
									>
										{{ option.label }}
									</button>
								</div>

								<FormField
									v-if="kind === 'gstin'"
									v-slot="{ id }"
									label="GSTIN *"
									:hint="gstinHint"
								>
									<input
										:id="id"
										v-model="gstin.value"
										type="text"
										autocapitalize="characters"
										autocomplete="off"
										maxlength="15"
										class="field uppercase tabular-nums"
										placeholder="33ABCDE1234F1Z5"
									/>
								</FormField>
								<div
									v-if="checkError"
									role="alert"
									class="flex items-start gap-3 rounded-field bg-surface-red-1 px-3 py-2"
								>
									<p class="min-w-0 flex-1 text-sm text-ink-red-8">
										{{ checkError }}
									</p>
									<Button
										v-if="kind === 'gstin' && canCheck"
										class="shrink-0"
										:loading="checking"
										@click="checkGstin"
										>Try again</Button
									>
								</div>
							</template>

							<!-- a new customer's details -->
							<template v-if="asksDetails">
								<FormField
									v-if="kind !== 'individual'"
									v-slot="{ id }"
									label="Company name *"
									:hint="
										org.mode === 'existing' && org.existing
											? `Joins the CRM organisation ${org.existing}.`
											: ''
									"
								>
									<input
										:id="id"
										v-model="org.values.organization"
										type="text"
										class="field"
										:readonly="fromPortal"
										placeholder="Velan Fabrics"
									/>
								</FormField>
								<div v-if="fromPortal" class="flex flex-col gap-1">
									<p class="text-sm font-medium text-ink-gray-8">
										Address (GST portal)
									</p>
									<p class="text-base text-ink-gray-9">
										{{ addressLine(address) }}
									</p>
									<p
										v-if="inactive"
										class="rounded-control bg-surface-amber-1 px-2 py-1 text-sm text-ink-amber-8"
									>
										The portal says this GSTIN is
										{{ gstin.registered.status }}.
									</p>
								</div>
								<div
									v-if="orgQuestions.length"
									class="grid items-start gap-4 md:grid-cols-2"
								>
									<QuestionPicker
										v-for="question in orgQuestions"
										:key="question.question_key"
										v-model="answers"
										:question="question"
									/>
								</div>
								<div
									v-if="needsAddress"
									class="grid items-start gap-4 md:grid-cols-2"
								>
									<FormField
										v-slot="{ id }"
										label="Pincode *"
										:hint="pincodeNote"
									>
										<input
											:id="id"
											v-model="address.pincode"
											type="text"
											inputmode="numeric"
											maxlength="6"
											class="field tabular-nums"
											placeholder="641604"
										/>
									</FormField>
									<FormField v-slot="{ id }" label="City *">
										<input
											:id="id"
											v-model="address.city"
											type="text"
											class="field"
											:list="cities.length ? `${id}-cities` : undefined"
											placeholder="Tiruppur"
										/>
										<datalist v-if="cities.length" :id="`${id}-cities`">
											<option
												v-for="city in cities"
												:key="city"
												:value="city"
											/>
										</datalist>
									</FormField>
									<FormField v-slot="{ id }" label="State *">
										<SelectField
											:id="id"
											v-model="address.state"
											:options="states"
											label="State"
											placeholder="Pick the state"
										/>
									</FormField>
									<FormField v-slot="{ id }" label="Street *">
										<input
											:id="id"
											v-model="address.address_line1"
											type="text"
											class="field"
											placeholder="12 Avinashi Road"
										/>
									</FormField>
									<FormField v-slot="{ id }" label="Area">
										<input
											:id="id"
											v-model="address.address_line2"
											type="text"
											class="field"
											placeholder="Near the bus stand"
										/>
									</FormField>
								</div>
							</template>
						</FormCard>

						<!-- the contact: only what is still open about it -->
						<FormCard v-if="asksContact">
							<h2 class="text-base font-semibold text-ink-gray-9">Contact</h2>
							<FormField
								v-if="askMobile"
								v-slot="{ id }"
								label="Mobile"
								:hint="`${contactName} has no mobile number yet.`"
							>
								<MobileInput :id="id" v-model="contact.values.mobile_no" />
							</FormField>
							<div v-if="contact.values.email" class="flex flex-col gap-2">
								<p class="text-base text-ink-gray-9 [overflow-wrap:anywhere]">
									{{ contact.values.email }}
									<span v-if="emailVerified" class="text-sm text-ink-green-7">
										· checked</span
									>
								</p>
								<template v-if="needsEmailCode">
									<p class="text-sm text-ink-gray-6">
										{{
											codeSent
												? "Type the 6-digit code sent to this email."
												: "Check this email with a code, or leave it out."
										}}
									</p>
									<div v-if="codeSent" class="flex gap-2">
										<input
											v-model="code"
											type="text"
											inputmode="numeric"
											maxlength="6"
											autocomplete="one-time-code"
											aria-label="Code from the email"
											class="field flex-1 tabular-nums"
											placeholder="6-digit code"
										/>
										<Button
											variant="solid"
											size="lg"
											class="btn-lg shrink-0"
											:disabled="code.trim().length < 6"
											:loading="verifying"
											@click="verifyCode"
										>
											Verify
										</Button>
									</div>
									<div class="flex flex-wrap gap-2">
										<Button :loading="sending" @click="sendCode">
											{{ codeSent ? "Send again" : "Send the code" }}
										</Button>
										<Button variant="ghost" @click="leaveEmailOut">
											Leave the email out
										</Button>
									</div>
									<p
										v-if="codeError"
										role="alert"
										class="text-sm text-ink-red-7"
									>
										{{ codeError }}
									</p>
								</template>
							</div>
							<p v-else-if="leftOut" class="text-sm text-ink-gray-6">
								{{ leftOut }} is left out.
								<button
									type="button"
									class="font-medium text-brand-ink underline"
									@click="contact.values.email = leftOut"
								>
									Put it back
								</button>
							</p>
							<div
								v-if="asksContactQuestions"
								class="grid items-start gap-4 md:grid-cols-2"
							>
								<QuestionPicker
									v-for="question in contactQuestions"
									:key="question.question_key"
									v-model="contactAnswers"
									:question="question"
								/>
							</div>
						</FormCard>

						<!-- what the deal needs and the lead doesn't say -->
						<FormCard v-if="dealFields.length">
							<h2 class="text-base font-semibold text-ink-gray-9">Deal</h2>
							<div class="grid items-start gap-4 md:grid-cols-2">
								<FormField
									v-for="field in dealFields"
									:key="field.fieldname"
									v-slot="{ id }"
									:label="`${field.label || field.fieldname} *`"
								>
									<SelectField
										v-if="field.options === 'CRM Deal Status'"
										:id="id"
										v-model="dealValues[field.fieldname]"
										:options="ctx.deal_statuses.map((s) => s.name)"
										:label="field.label || 'Status'"
									/>
									<DateField
										v-else-if="field.fieldtype === 'Date'"
										:id="id"
										v-model="dealValues[field.fieldname]"
										:min="today"
										:label="field.label || field.fieldname"
										clearable
									/>
									<input
										v-else
										:id="id"
										v-model="dealValues[field.fieldname]"
										class="field"
									/>
								</FormField>
							</div>
						</FormCard>
					</div>

					<!-- everything that is saved, as it stands: read it before converting -->
					<div>
						<FormCard>
							<h2 class="text-base font-semibold text-ink-gray-9">
								What will be saved
							</h2>
							<section
								v-for="part in reviewSections"
								:key="part.title"
								class="flex flex-col gap-1.5 border-t border-outline-gray-1 pt-3"
							>
								<h3 class="text-sm font-semibold text-ink-gray-7">
									{{ part.title }}
								</h3>
								<dl class="flex flex-col gap-1.5">
									<div
										v-for="row in part.rows"
										:key="row.label"
										class="grid grid-cols-[6.5rem_1fr] items-baseline gap-3"
									>
										<dt class="text-sm text-ink-gray-6">{{ row.label }}</dt>
										<dd
											class="min-w-0 whitespace-pre-line text-base [overflow-wrap:anywhere]"
											:class="
												row.value ? 'text-ink-gray-9' : 'text-ink-amber-8'
											"
										>
											{{ row.value || "Not given" }}
										</dd>
									</div>
								</dl>
							</section>
						</FormCard>
					</div>
				</div>
			</div>
		</PageBody>

		<FormFooter
			v-if="ready && !followUp"
			wide
			:label="finishLabel"
			:note="footerNote"
			:error="error"
			:disabled="problems.length > 0"
			:loading="saving"
			@submit="finish"
		/>
	</div>
</template>

<script setup>
import dayjs from "dayjs";
import { Button } from "frappe-ui";
import { markConverted } from "@/utils/convert";
import { toast } from "@/utils/toast";
import { computed, reactive, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import DateField from "@/components/DateField.vue";
import FormCard from "@/components/FormCard.vue";
import FormField from "@/components/FormField.vue";
import FormFooter from "@/components/FormFooter.vue";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import MobileInput from "@/components/MobileInput.vue";
import PageBody from "@/components/PageBody.vue";
import QuestionPicker from "@/components/QuestionPicker.vue";
import SelectField from "@/components/SelectField.vue";
import { isRoomy } from "@/desktop";
import { errorText, get, post } from "@/utils/api";
import { quantity } from "@/utils/format";
import { mobileProblem } from "@/utils/phone";
import {
	CUSTOMER_TYPE,
	GST_GATE,
	GSTIN_FORMAT,
	PINCODE_FORMAT,
	answerLabel,
	cleaned,
	unansweredMandatory,
	visibleQuestions,
} from "@/utils/wizard";

// One page: the customer, what is still open about the contact, what the deal needs, and beside it all
// that will be saved. A part shows only while it has something to ask.
// Two uses: a lead becoming a deal (/lead/:name/convert), and a deal made without an ERPNext
// customer (/deal/:name/customer, then on to the quote or order in ?next=).
const props = defineProps({ name: { type: String, required: true } });
const route = useRoute();
const router = useRouter();
const forLead = route.meta.wizard === "lead";

const loading = ref(true);
const loadError = ref("");
const ready = ref(false);
const ctx = ref(null);
const saving = ref(false);
const error = ref("");
const followUp = ref(null);
const madeDeal = ref("");
// what the deal takes from the existing customer picked (sales_one/deal_customer.py)
const customerDetails = ref(null);

const kind = ref("gstin");
const gstin = reactive({
	value: "",
	checked: "",
	existing: [],
	customer: "",
	newCustomer: false,
	registered: null,
});
const org = reactive({ mode: "new", existing: "", values: {} });
// customers the lead may already be, and that the salesperson said it is none of them
const leadMatches = ref([]);
const pickedNew = ref(false);
// the lead's own products, which go to the deal; null while unknown
const products = ref(null);
// asked for only when the lead has none; stays while it is typed
const askMobile = ref(false);
const leftOut = ref("");
const contact = reactive({ mode: "new", existing: "", values: {} });
const answers = ref({});
const contactAnswers = ref({});
const address = reactive({
	address_line1: "",
	address_line2: "",
	city: "",
	state: "",
	pincode: "",
	country: "India",
	gstin: "",
});
const dealValues = reactive({});
const checking = ref(false);
const checkError = ref("");
const loadingMatches = ref(false);
const pincodeInfo = ref(null);
const lookingUp = ref(false);
const code = ref("");
const codeSent = ref(false);
const sending = ref(false);
const verifying = ref(false);
const verifiedEmail = ref("");
const codeError = ref("");

const setup = computed(() => (forLead ? ctx.value?.customer : ctx.value?.setup) || {});
const title = computed(() => (forLead ? "Convert to deal" : "Set up the customer"));
const subtitle = computed(
	() => (forLead ? ctx.value?.lead?.lead_name : ctx.value?.deal?.organization) || ""
);
const kinds = computed(() => [
	{ value: "gstin", label: "Has GSTIN" },
	{ value: "business", label: "Business, no GSTIN" },
	...(hasOption(CUSTOMER_TYPE, "individual")
		? [{ value: "individual", label: "Individual" }]
		: []),
]);

const existingCustomer = computed(() => gstin.customer);
const fromPortal = computed(() => kind.value === "gstin" && Boolean(gstin.registered));
const needsAddress = computed(() => kind.value !== "gstin" && !gstin.customer);
// matches are shown and none is picked yet
const undecided = computed(
	() => !gstin.checked && gstin.existing.length > 0 && !gstin.customer && !gstin.newCustomer
);
const asksKind = computed(
	() => !loadingMatches.value && !undecided.value && (!gstin.customer || Boolean(gstin.checked))
);
const asksDetails = computed(
	() => asksKind.value && !gstin.customer && (kind.value !== "gstin" || fromPortal.value)
);
const contactName = computed(
	() =>
		[contact.values.first_name, contact.values.last_name].filter(Boolean).join(" ") ||
		ctx.value?.lead?.lead_name ||
		ctx.value?.deal?.lead_name ||
		"The contact"
);
const emailVerified = computed(
	() => Boolean(contact.values.email) && norm(contact.values.email) === norm(verifiedEmail.value)
);
const needsEmailCode = computed(
	() =>
		forLead && contact.mode === "new" && Boolean(contact.values.email) && !emailVerified.value
);

// the questions the first step already answered are not asked again
const HIDDEN = new Set([CUSTOMER_TYPE, GST_GATE]);
const orgQuestions = computed(() =>
	visibleQuestions(setup.value.organization_questions, answers.value).filter(
		(q) =>
			!HIDDEN.has(q.question_key) || (q.question_key === GST_GATE && kind.value !== "gstin")
	)
);
const contactQuestions = computed(() =>
	visibleQuestions(setup.value.contact_questions, contactAnswers.value)
);

const asksContactQuestions = computed(
	() => !existingCustomer.value && contactQuestions.value.length > 0
);
const asksContact = computed(
	() =>
		asksContactQuestions.value ||
		(forLead &&
			!madeDeal.value &&
			contact.mode === "new" &&
			Boolean(askMobile.value || contact.values.email || leftOut.value))
);

const canCheck = computed(() => GSTIN_FORMAT.test(normGstin(gstin.value)));
const inactive = computed(() => {
	const status = (gstin.registered?.status || "").toLowerCase();
	return Boolean(status) && status !== "active";
});
const gstinHint = computed(() => {
	if (checking.value) return "Checking on the GST portal…";
	if (gstin.registered) return "Name and address filled in from the GST portal.";
	return gstin.checked ? "" : "The name and address fill in from it.";
});
const cities = computed(() => pincodeInfo.value?.cities || []);
const states = computed(() => {
	const first = pincodeInfo.value?.states || [];
	return [...first, ...(setup.value.india_states || []).filter((s) => !first.includes(s))];
});
const pincodeNote = computed(() => {
	if (lookingUp.value) return "Looking up the pincode…";
	if (!pincodeInfo.value) return "";
	if (!cities.value.length) return "Pincode not found: pick the state and type the city.";
	return "City and state filled in.";
});

const today = dayjs().format("YYYY-MM-DD");

// the deal's required fields the lead doesn't fill
const dealFields = computed(() =>
	// a deal already made has them
	forLead && !madeDeal.value
		? flatten(ctx.value?.deal_layout).filter(
				(f) => f.reqd && !(ctx.value.deal_defaults || {})[f.fieldname]
		  )
		: []
);

// everything still missing, in the page's order
const problems = computed(() => {
	const list = [];
	if (loadingMatches.value) list.push("Looking for matching customers…");
	else if (undecided.value) list.push("Pick the customer, or a new one.");
	else if (gstin.checked && gstin.existing.length && !gstin.customer)
		list.push("Pick the customer.");
	else if (asksKind.value && kind.value === "gstin" && !gstin.checked)
		list.push(
			checking.value
				? "Checking the GSTIN…"
				: checkError.value
				? "The GSTIN isn't checked yet."
				: "Type the 15-character GSTIN, or pick another kind."
		);
	if (asksDetails.value) {
		if (kind.value !== "individual" && !(org.values.organization || "").trim())
			list.push("Type the company name.");
		for (const q of unansweredMandatory(setup.value.organization_questions, answers.value))
			list.push(`Answer “${q.label}”.`);
		if (needsAddress.value)
			for (const [field, label] of [
				["pincode", "pincode"],
				["city", "city"],
				["state", "state"],
				["address_line1", "street"],
			])
				if (!(address[field] || "").trim()) list.push(`Type the ${label}.`);
	}
	if (asksContact.value) {
		if (askMobile.value && mobileProblem(contact.values.mobile_no))
			list.push("Correct the mobile number, or leave it empty.");
		if (needsEmailCode.value) list.push("Check the email with the code, or leave it out.");
		if (asksContactQuestions.value)
			for (const q of unansweredMandatory(
				setup.value.contact_questions,
				contactAnswers.value
			))
				list.push(`Answer “${q.label}”.`);
	}
	for (const f of dealFields.value)
		if (!dealValues[f.fieldname]) list.push(`Fill in ${f.label || f.fieldname}.`);
	return list;
});
const footerNote = computed(() => {
	const [first, ...rest] = problems.value;
	if (!first) return finishNote.value;
	return rest.length ? `${first} ${rest.length} more to fill in.` : first;
});

const finishLabel = computed(() => {
	if (!forLead) return existingCustomer.value ? "Use this customer" : "Set up the customer";
	return "Convert to deal";
});
const finishNote = computed(() =>
	existingCustomer.value
		? "The deal takes the customer's details and contact; nothing on the customer changes."
		: "Makes the ERPNext customer. The office checks and enables it before quotes and orders."
);
// The answers as short field labels ("Customer Group", not the whole question); answers that land on
// the same field (the GST questions) share one row.
function answerRows(questions, given) {
	const rows = new Map();
	for (const q of questions) {
		const value = answerLabel(q, given);
		if (!value) continue;
		const label = q.question_key === GST_GATE ? "GST registered" : q.target_label || q.label;
		rows.set(label, rows.has(label) ? `${rows.get(label)} · ${value}` : value);
	}
	return [...rows].map(([label, value]) => ({ label, value }));
}

const reviewSections = computed(() => {
	const chosen = gstin.existing.find((c) => c.customer === gstin.customer);
	const contactRows = [
		{ label: "Name", value: contactName.value },
		{ label: "Mobile", value: contact.values.mobile_no || contact.values.phone },
		{ label: "Email", value: contact.values.email },
		...(chosen ? [] : answerRows(contactQuestions.value, contactAnswers.value)),
	];
	if (chosen) return [...existingCustomerSections(chosen, contactRows), ...dealSections()];
	const questions = visibleQuestions(setup.value.organization_questions, answers.value);
	const onAddress = (q) => q.target_doctype === "Address";
	return [
		{
			title: "Customer",
			rows: [
				{
					label: "Name",
					value:
						kind.value === "individual" ? contactName.value : org.values.organization,
				},
				...(kind.value === "individual" ? [] : [{ label: "GSTIN", value: gstin.checked }]),
				...answerRows(
					questions.filter((q) => !onAddress(q)),
					answers.value
				),
				{ label: "Address", value: addressLine(address) },
				...answerRows(questions.filter(onAddress), answers.value),
			],
		},
		{ title: "Contact", rows: contactRows },
		...dealSections(),
	];
});

// the deal's own values, and what comes along from the lead
function dealSections() {
	if (!forLead) return [];
	const lead = ctx.value.lead;
	const rows = dealFields.value.map((field) => ({
		label: field.label || field.fieldname,
		value:
			field.fieldtype === "Date" && dealValues[field.fieldname]
				? dayjs(dealValues[field.fieldname]).format("D MMM YYYY")
				: dealValues[field.fieldname],
	}));
	if (products.value)
		rows.push({
			label: "Products",
			value: products.value
				.map((line) =>
					[
						[line.fabric || line.item_name, line.colour].filter(Boolean).join(" "),
						line.qty && quantity(line.qty, line.uom),
					]
						.filter(Boolean)
						.join(" · ")
				)
				.join("\n"),
		});
	rows.push(
		...[
			{ label: "Source", value: lead.source },
			{ label: "Territory", value: lead.territory },
		].filter((row) => row.value)
	);
	return [{ title: "Deal", rows }];
}

// An existing customer: the deal takes its details and its main contact (sales_one/deal_customer.py);
// the lead's person stays on the deal as a second contact.
function existingCustomerSections(chosen, contactRows) {
	const taken = customerDetails.value || {};
	const main = taken.contact;
	const sections = [
		{
			title: "Customer",
			rows: [
				{ label: "Name", value: `${chosen.customer_name} (existing)` },
				{ label: "Group", value: chosen.customer_group },
				{ label: "Territory", value: taken.territory },
				{ label: "Industry", value: taken.industry },
				{ label: "Sales person", value: chosen.sales_persons?.join(", ") },
				{
					label: "Address",
					value: chosen.addresses?.[0] && addressLine(chosen.addresses[0]),
				},
			].filter((row) => row.value),
		},
	];
	if (main)
		sections.push({
			title: "Deal contact (customer's)",
			rows: [
				{ label: "Name", value: main.full_name },
				{ label: "Mobile", value: main.mobile_no || main.phone },
				{ label: "Email", value: main.email_id },
			].filter((row) => row.value),
		});
	sections.push({ title: main ? "Also on the deal" : "Contact", rows: contactRows });
	return sections;
}

const norm = (v) =>
	String(v ?? "")
		.trim()
		.toLowerCase();
const normGstin = (v) =>
	String(v ?? "")
		.trim()
		.toUpperCase();
const addressLine = (a) =>
	[a?.address_line1, a?.address_line2, a?.city, a?.state, a?.pincode].filter(Boolean).join(", ");

function hasOption(key, value) {
	const q = (setup.value.organization_questions || []).find((x) => x.question_key === key);
	return (q?.options || []).some((o) => o.value === value);
}

function flatten(node) {
	if (!node || typeof node !== "object") return [];
	if (Array.isArray(node)) return node.flatMap(flatten);
	if (node.fieldname && node.fieldtype) return [node];
	return Object.values(node).flatMap(flatten);
}

function summary(row) {
	const parts = [];
	if (row.matched_by === "mobile") parts.push("Same mobile number");
	if (row.addresses?.[0]) parts.push(addressLine(row.addresses[0]));
	if (row.sales_persons?.length) parts.push(`Sales: ${row.sales_persons.join(", ")}`);
	return parts.join(" · ") || row.customer;
}

async function load() {
	loading.value = true;
	loadError.value = "";
	try {
		ctx.value = forLead
			? await get("pranera_crm.api.get_wizard_context", { lead: props.name })
			: await get("sales_one.api.create.get_deal_customer_setup", { deal: props.name });
		if (forLead) {
			if (ctx.value.converted && ctx.value.deal) return openDeal(ctx.value.deal, true);
			if (ctx.value.lost) throw new Error("A lost lead can't become a deal. Move it first.");
			start();
		} else {
			if (ctx.value.customer) return goNext(true);
			start();
		}
	} catch (e) {
		loadError.value = errorText(e, "The wizard couldn't be opened. Try again.");
	} finally {
		loading.value = false;
	}
}

function start() {
	const c = ctx.value;
	if (forLead) {
		const pick = (fields) =>
			Object.fromEntries(
				(fields || []).map((f) => [f.fieldname, c.lead[f.fieldname] ?? ""])
			);
		org.values = pick(c.organization_fields);
		contact.values = pick(c.contact_fields);
		if (c.candidates?.auto_organization)
			Object.assign(org, { mode: "existing", existing: c.candidates.auto_organization });
		if (c.candidates?.auto_contact)
			Object.assign(contact, { mode: "existing", existing: c.candidates.auto_contact });
		Object.assign(dealValues, c.deal_defaults || {});
		// CRM's own default for a new deal: the first open stage
		const firstOpen = (c.deal_statuses || []).find((st) => st.type === "Open");
		if (!dealValues.status && firstOpen) dealValues.status = firstOpen.name;
	} else {
		org.values = { organization: c.deal.organization || "" };
		contact.values = {
			first_name: c.deal.lead_name,
			mobile_no: c.deal.mobile_no,
			email: c.deal.email,
		};
		contact.mode = "existing";
	}
	askMobile.value =
		forLead &&
		contact.mode === "new" &&
		"mobile_no" in contact.values &&
		!contact.values.mobile_no &&
		!contact.values.phone;
	answerCustomerType();
	if (forLead) loadProducts();
	else gstin.newCustomer = true;
	ready.value = true;
	// the GSTIN typed on the lead: checked straight away, so the portal's name and address fill in
	const leadGstin = forLead ? c.lead.custom_gstin : c.deal.gstin;
	if (leadGstin) gstin.value = leadGstin;
	if (forLead && !canCheck.value) findLeadCustomer();
}

async function loadProducts() {
	try {
		products.value = await get("sales_one.api.create.get_record_products", {
			doctype: "CRM Lead",
			name: props.name,
		});
	} catch {
		/* the summary leaves them out; they go to the deal all the same */
	}
}

function leaveEmailOut() {
	leftOut.value = contact.values.email;
	contact.values.email = "";
}

// A lead with no GSTIN: customers with the lead's mobile number or company name are shown at once,
// so an existing customer isn't set up again. One clear match (the only one, or the only one with
// the lead's number) is picked; the deal then takes that customer's details (deal_customer.py).
async function findLeadCustomer() {
	loadingMatches.value = true;
	try {
		const rows = await get("pranera_crm.erpnext_customer.customers_for_lead", {
			lead: props.name,
		});
		if (gstin.checked) return;
		leadMatches.value = rows;
		gstin.existing = rows;
		const byMobile = rows.filter((row) => row.matched_by === "mobile");
		const clear = rows.length === 1 ? rows[0] : byMobile.length === 1 ? byMobile[0] : null;
		if (clear) chooseCustomer(clear.customer);
		else if (!rows.length) chooseCustomer("");
	} catch (e) {
		checkError.value = errorText(e, "Matching customers couldn't be looked up.");
	} finally {
		loadingMatches.value = false;
	}
}

function answerCustomerType() {
	const value = kind.value === "individual" ? "individual" : "company";
	if (hasOption(CUSTOMER_TYPE, value)) answers.value[CUSTOMER_TYPE] = value;
}

function resetCheck() {
	Object.assign(gstin, {
		checked: "",
		existing: leadMatches.value,
		customer: "",
		newCustomer: pickedNew.value || !leadMatches.value.length,
		registered: null,
	});
	checkError.value = "";
}

function setKind(value) {
	if (kind.value === value) return;
	kind.value = value;
	resetCheck();
	answerCustomerType();
	if (gstin.newCustomer) unregistered();
	// back to the GSTIN typed before
	else if (canCheck.value) checkGstin();
}

// a new customer without a GSTIN
function unregistered() {
	if (kind.value === "gstin") return canCheck.value && checkGstin();
	if (hasOption(GST_GATE, "no") && answers.value[GST_GATE] !== "outside")
		answers.value[GST_GATE] = "no";
	address.gstin = "";
}

function chooseCustomer(customer) {
	gstin.customer = customer;
	gstin.newCustomer = !customer;
	if (gstin.checked) return;
	pickedNew.value = !customer;
	if (!customer) unregistered();
}

async function checkGstin() {
	if (checking.value) return;
	const asked = normGstin(gstin.value);
	const stale = () => kind.value !== "gstin" || normGstin(gstin.value) !== asked;
	checking.value = true;
	checkError.value = "";
	try {
		const result = await post("sales_one.api.create.check_customer_gstin", { gstin: asked });
		if (stale()) return;
		Object.assign(gstin, {
			value: result.gstin,
			checked: result.gstin,
			existing: result.existing || [],
			customer: result.existing?.length === 1 ? result.existing[0].customer : "",
			newCustomer: false,
			registered: result.registered || null,
		});
		if (result.registered) {
			// a new customer: the portal's name and address are used as they are
			Object.assign(org, { mode: "new", existing: "" });
			org.values.organization = result.registered.business_name || org.values.organization;
			if (hasOption(GST_GATE, "yes")) answers.value[GST_GATE] = "yes";
			Object.assign(address, { ...result.registered.address, gstin: result.gstin });
		}
	} catch (e) {
		if (stale()) return;
		resetCheck();
		checkError.value = errorText(e, "The GSTIN couldn't be checked. Try again.");
	} finally {
		checking.value = false;
		// another whole GSTIN was typed meanwhile
		if (stale() && kind.value === "gstin" && canCheck.value) checkGstin();
	}
}

watch(
	() => gstin.customer,
	async (customer) => {
		customerDetails.value = null;
		if (!customer) return;
		try {
			const details = await get("sales_one.api.create.get_customer_for_deal", { customer });
			if (gstin.customer === customer) customerDetails.value = details;
		} catch (e) {
			toast.error("The customer's details couldn't be read", errorText(e));
		}
	}
);

watch(
	() => normGstin(gstin.value),
	(value) => {
		if (gstin.checked === value) return;
		if (gstin.checked) resetCheck();
		checkError.value = "";
		// a whole GSTIN is looked up at once
		if (kind.value === "gstin" && canCheck.value) checkGstin();
	}
);

watch(
	() => (address.pincode || "").trim(),
	async (pincode) => {
		if (!PINCODE_FORMAT.test(pincode) || fromPortal.value) {
			pincodeInfo.value = null;
			return;
		}
		lookingUp.value = true;
		try {
			const info = await get("pranera_crm.pincode.pincode_details", { pincode });
			if ((address.pincode || "").trim() !== pincode) return;
			pincodeInfo.value = info;
			if (info.state) address.state = info.state;
			if (info.cities.length && !info.cities.some((c) => norm(c) === norm(address.city)))
				address.city = info.cities[0];
		} catch {
			pincodeInfo.value = null;
		} finally {
			lookingUp.value = false;
		}
	}
);

// Dynamic answers (e.g. sales persons for a territory) are re-read as earlier answers change.
let refreshTimer = null;
watch(
	() => JSON.stringify(answers.value),
	() => {
		clearTimeout(refreshTimer);
		const questions = setup.value.organization_questions || [];
		if (!setup.value.enabled || !questions.some((q) => q.question_type === "Dynamic")) return;
		refreshTimer = setTimeout(async () => {
			try {
				const fresh = await post("pranera_crm.erpnext_customer.refresh_questions", {
					scope: "Organization",
					answers: { ...answers.value },
				});
				const byKey = Object.fromEntries(fresh.map((q) => [q.question_key, q.options]));
				for (const q of questions)
					if (q.question_key in byKey) q.options = byKey[q.question_key];
			} catch {
				/* the options already shown stay */
			}
		}, 400);
	}
);

async function sendCode() {
	sending.value = true;
	codeError.value = "";
	try {
		await post("pranera_crm.email_verification.send_email_otp", {
			lead: props.name,
			email: contact.values.email.trim(),
		});
		codeSent.value = true;
	} catch (e) {
		codeError.value = errorText(e, "The code couldn't be sent. Try again.");
	} finally {
		sending.value = false;
	}
}

async function verifyCode() {
	verifying.value = true;
	codeError.value = "";
	try {
		await post("pranera_crm.email_verification.verify_email_otp", {
			lead: props.name,
			email: contact.values.email.trim(),
			otp: code.value.trim(),
		});
		verifiedEmail.value = contact.values.email;
	} catch (e) {
		codeError.value = errorText(e, "That code didn't match. Try again.");
	} finally {
		verifying.value = false;
	}
}

function customerArgs() {
	return {
		customer_answers: cleaned(answers.value),
		contact_customer_answers: cleaned(contactAnswers.value),
		customer_address: needsAddress.value || fromPortal.value ? cleaned(address) : {},
		customer_existing_address: "",
		customer_overrides: {},
	};
}

async function finish() {
	saving.value = true;
	error.value = "";
	try {
		if (!forLead) await finishDeal(false);
		else if (madeDeal.value) await finishDeal(false);
		else await convert();
	} catch (e) {
		error.value = errorText(e, "That didn't go through. Try again.");
	} finally {
		saving.value = false;
	}
}

async function convert() {
	const result = existingCustomer.value
		? await post("sales_one.api.create.convert_lead_for_customer", {
				lead: props.name,
				deal: cleaned(dealValues),
				customer: existingCustomer.value,
				existing_contact: contact.mode === "existing" ? contact.existing : "",
				lead_updates: contact.mode === "new" ? contact.values : {},
		  })
		: await convertForNewCustomer();
	madeDeal.value = result.deal;
	await setPickedStatus();
	settle(result);
}

function convertForNewCustomer() {
	const leadUpdates = {
		...(org.mode === "new" ? org.values : {}),
		...(contact.mode === "new" ? contact.values : {}),
	};
	return post("pranera_crm.api.convert", {
		lead: props.name,
		deal: cleaned(dealValues),
		existing_organization: org.mode === "existing" ? org.existing : "",
		existing_contact: contact.mode === "existing" ? contact.existing : "",
		lead_updates: leadUpdates,
		setup_customer: Boolean(setup.value.enabled),
		...customerArgs(),
	});
}

// opened by picking a Won status ("Converted to Deal"): CRM's conversion sets Qualified, so the lead
// gets the status that was picked. The deal is made either way; a failure here only says so.
async function setPickedStatus() {
	const status = route.query.status;
	if (!status) return;
	try {
		await post("sales_one.api.pipeline.move_stage", {
			doctype: "CRM Lead",
			name: props.name,
			status,
		});
	} catch (e) {
		toast.error(`The lead wasn't moved to ${status}`, errorText(e, "Change it on the lead."));
	}
}

async function finishDeal(confirm) {
	const deal = forLead ? madeDeal.value : props.name;
	if (existingCustomer.value) {
		await post("sales_one.api.create.link_deal_customer", {
			deal,
			customer: existingCustomer.value,
		});
		toast.success("Customer linked");
		return forLead ? openDeal(deal, true, true) : goNext();
	}
	madeDeal.value = deal;
	await setUpCustomer(confirm);
}

// Run (or retry) just the customer part for a deal that already exists.
async function setUpCustomer(confirm) {
	saving.value = true;
	try {
		const result = await post("pranera_crm.api.setup_customer_for_deal", {
			deal: madeDeal.value,
			...customerArgs(),
			confirm_duplicate_customer: confirm,
		});
		settle({ ...result, deal: madeDeal.value });
	} catch (e) {
		followUp.value = {
			type: "error",
			message: errorText(e, "The customer couldn't be set up."),
		};
	} finally {
		saving.value = false;
	}
}

function settle(result) {
	if (result.duplicate_customer)
		followUp.value = { type: "duplicate", existing: result.duplicate_customer };
	else if (result.customer_error)
		followUp.value = { type: "error", message: result.customer_error };
	else {
		followUp.value = null;
		// a new customer waits for the office, so the deal (which says so) comes next, not the form
		toast.success(forLead ? `Converted to ${result.deal}` : "Customer set up");
		openDeal(result.deal, true, forLead);
	}
}

// converted: the deal asks for its next follow-up when the lead had none to carry over (Record.vue)
function openDeal(deal = madeDeal.value, replace = false, converted = false) {
	if (converted) markConverted(deal);
	const target = { name: "Deal", params: { name: deal } };
	return replace ? router.replace(target) : router.push(target);
}

// After a deal's customer is set up: on to the quote or order it was opened for.
function goNext(replace = true) {
	const next = { quote: "NewQuotation", order: "NewOrder" }[route.query.next];
	const target = next
		? {
				name: next,
				query: { doctype: "CRM Deal", name: props.name, title: route.query.title },
		  }
		: { name: "Deal", params: { name: props.name } };
	return replace ? router.replace(target) : router.push(target);
}

load();
</script>
