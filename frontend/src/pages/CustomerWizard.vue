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
						<Button size="lg" class="flex-1 btn-round" @click="editAgain"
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
							@click="editAgain"
							>Fix and try again</Button
						>
					</div>
				</template>
			</section>

			<template v-else-if="ready">
				<ol
					class="grid gap-1.5"
					:style="{ gridTemplateColumns: `repeat(${steps.length}, 1fr)` }"
				>
					<li v-for="(item, index) in steps" :key="item.key" class="flex flex-col gap-1">
						<span
							class="h-1 rounded-full"
							:class="
								index <= stepIndex ? 'bg-surface-gray-10' : 'bg-surface-gray-3'
							"
						/>
						<span
							class="text-sm"
							:class="
								index === stepIndex
									? 'font-medium text-ink-gray-9'
									: 'text-ink-gray-5'
							"
							>{{ item.label }}</span
						>
					</li>
				</ol>

				<div class="form-page">
					<div class="form-columns">
						<div>
							<FormCard :title="stepTitle">
								<!-- 1. is it a registered business? -->
								<template v-if="step === 'business'">
									<div
										class="grid gap-2 md:grid-cols-3"
										role="radiogroup"
										aria-label="What kind of customer"
									>
										<button
											v-for="option in kinds"
											:key="option.value"
											type="button"
											role="radio"
											:aria-checked="kind === option.value"
											class="flex items-start gap-3 rounded-card border px-4 py-3 text-left"
											:class="
												kind === option.value
													? 'border-brand bg-brand-soft'
													: 'border-outline-gray-2 bg-surface-base hover:bg-surface-gray-1 active:bg-surface-gray-2'
											"
											@click="setKind(option.value)"
										>
											<span
												class="mt-0.5 grid size-5 shrink-0 place-items-center rounded-full border-2"
												:class="
													kind === option.value
														? 'border-brand'
														: 'border-outline-gray-3'
												"
											>
												<span
													v-if="kind === option.value"
													class="size-2.5 rounded-full bg-brand"
												/>
											</span>
											<span class="flex flex-col">
												<span
													class="text-base font-medium text-ink-gray-9"
													>{{ option.label }}</span
												>
												<span class="text-sm text-ink-gray-6">{{
													option.description
												}}</span>
											</span>
										</button>
									</div>

									<template v-if="kind === 'gstin'">
										<FormField v-slot="{ id }" label="GSTIN">
											<div class="flex gap-2">
												<input
													:id="id"
													v-model="gstin.value"
													type="text"
													autocapitalize="characters"
													autocomplete="off"
													maxlength="15"
													class="field flex-1 uppercase tabular-nums"
													placeholder="33ABCDE1234F1Z5"
												/>
												<Button
													size="lg"
													class="btn-lg shrink-0"
													:disabled="!canCheck"
													:loading="checking"
													@click="checkGstin"
												>
													Check
												</Button>
											</div>
										</FormField>
										<p
											v-if="checkError"
											role="alert"
											class="text-sm text-ink-red-7"
										>
											{{ checkError }}
										</p>
									</template>
									<p v-if="loadingMatches" class="text-sm text-ink-gray-6">
										Looking for customers this may already be…
									</p>

									<!-- customers that already have the GSTIN (or the lead's number or name) -->
									<section
										v-if="gstin.existing.length"
										class="panel flex flex-col"
									>
										<p
											class="px-4 pb-1 pt-3 text-sm font-medium text-ink-gray-6"
										>
											{{
												gstin.checked
													? "Already a customer"
													: "This may already be"
											}}
										</p>
										<button
											v-for="row in gstin.existing"
											:key="row.customer"
											type="button"
											class="flex items-center gap-3 border-t border-outline-gray-1 px-4 py-2.5 text-left first-of-type:border-t-0 hover:bg-surface-gray-1 active:bg-surface-gray-2"
											:aria-pressed="gstin.customer === row.customer"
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
											class="flex items-center gap-3 border-t border-outline-gray-1 px-4 py-2.5 text-left hover:bg-surface-gray-1 active:bg-surface-gray-2"
											:aria-pressed="gstin.newCustomer"
											@click="chooseCustomer('')"
										>
											<span
												class="grid size-8 place-items-center rounded-full bg-surface-gray-2"
											>
												<LucidePlus class="size-4 text-ink-gray-6" />
											</span>
											<span class="flex-1 text-base text-ink-gray-9"
												>A new customer</span
											>
											<LucideCheck
												v-if="gstin.newCustomer"
												class="size-5 shrink-0 text-brand-ink"
											/>
										</button>
									</section>

									<!-- a GSTIN no customer has: the GST portal's name and address -->
									<section
										v-if="gstin.registered"
										class="panel flex flex-col gap-1 p-4"
									>
										<p class="text-sm font-medium text-ink-gray-6">
											From the GST portal
										</p>
										<p class="text-base font-medium text-ink-gray-9">
											{{ gstin.registered.business_name }}
										</p>
										<p class="text-sm text-ink-gray-6">
											{{ addressLine(gstin.registered.address) }}
										</p>
										<p
											v-if="inactive"
											class="mt-1 rounded-control bg-surface-amber-1 px-2 py-1 text-sm text-ink-amber-8"
										>
											The portal says this GSTIN is
											{{ gstin.registered.status }}.
										</p>
									</section>
								</template>

								<!-- 2. the new customer's details -->
								<template v-else-if="step === 'details'">
									<FormField
										v-if="kind !== 'individual'"
										v-slot="{ id }"
										label="Company name"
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
									<p
										v-if="org.mode === 'existing' && org.existing"
										class="text-sm text-ink-gray-6"
									>
										Joins the CRM organisation {{ org.existing }}.
									</p>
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

									<!-- the customer's address: from the GST portal, or typed from the pincode -->
									<section
										v-if="fromPortal"
										class="panel flex flex-col gap-1 p-4"
									>
										<p class="text-sm font-medium text-ink-gray-6">
											Address (GST portal)
										</p>
										<p class="text-base text-ink-gray-9">
											{{ addressLine(address) }}
										</p>
									</section>
									<template v-else-if="needsAddress">
										<h2 class="pt-1 text-base font-semibold text-ink-gray-9">
											Address
										</h2>
										<div class="grid items-start gap-4 md:grid-cols-2">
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
													:list="
														cities.length ? `${id}-cities` : undefined
													"
													placeholder="Tiruppur"
												/>
												<datalist
													v-if="cities.length"
													:id="`${id}-cities`"
												>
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
								</template>

								<!-- 3. the contact: questions, and the email code -->
								<template v-else-if="step === 'contact'">
									<section class="panel flex items-center gap-3 p-4">
										<InitialsAvatar :name="contactName" size="sm" />
										<span class="flex min-w-0 flex-col">
											<span class="truncate text-base text-ink-gray-9">{{
												contactName
											}}</span>
											<span class="truncate text-sm text-ink-gray-6">{{
												[contactValues.mobile_no, contactValues.email]
													.filter(Boolean)
													.join(" · ")
											}}</span>
										</span>
									</section>
									<div
										v-if="contactQuestions.length"
										class="grid items-start gap-4 md:grid-cols-2"
									>
										<QuestionPicker
											v-for="question in contactQuestions"
											:key="question.question_key"
											v-model="contactAnswers"
											:question="question"
										/>
									</div>
									<section
										v-if="needsEmailCode"
										class="panel flex flex-col gap-3 p-4"
									>
										<p class="text-base text-ink-gray-9">
											Check the email {{ contactValues.email }} with a code
											before converting.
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
											<Button
												variant="ghost"
												@click="contactValues.email = ''"
											>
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
									</section>
									<p v-else-if="emailVerified" class="text-sm text-ink-green-7">
										Email checked.
									</p>
								</template>

								<!-- 4. review: what the deal still needs first, then one aligned summary per part -->
								<template v-else>
									<section v-if="dealFields.length" class="flex flex-col gap-2">
										<h2
											class="text-xs font-semibold uppercase tracking-wide text-ink-gray-5"
										>
											Deal
										</h2>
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
									</section>
									<section
										v-for="part in reviewSections"
										:key="part.title"
										class="flex flex-col gap-2"
									>
										<h2
											class="text-xs font-semibold uppercase tracking-wide text-ink-gray-5"
										>
											{{ part.title }}
										</h2>
										<dl class="panel flex flex-col">
											<div
												v-for="row in part.rows"
												:key="row.label"
												class="grid grid-cols-[8.5rem_1fr] items-baseline gap-3 border-t border-outline-gray-1 px-4 py-2.5 first:border-t-0"
											>
												<dt class="text-sm text-ink-gray-6">
													{{ row.label }}
												</dt>
												<dd
													class="min-w-0 break-words text-base text-ink-gray-9"
												>
													{{ row.value }}
												</dd>
											</div>
										</dl>
									</section>
								</template>
							</FormCard>
						</div>
						<div v-if="isRoomy && known.length">
							<FormCard :title="forLead ? 'From the lead' : 'From the deal'">
								<dl class="flex flex-col gap-3">
									<div v-for="row in known" :key="row.label" class="min-w-0">
										<dt class="text-sm text-ink-gray-6">{{ row.label }}</dt>
										<dd class="break-words text-base text-ink-gray-9">
											{{ row.value }}
										</dd>
									</div>
								</dl>
							</FormCard>
						</div>
					</div>
				</div>
			</template>
		</PageBody>

		<footer
			v-if="ready && !followUp"
			class="safe-bottom shrink-0 border-t border-outline-gray-1 bg-surface-base"
		>
			<div class="page-frame">
				<div
					class="page-col flex flex-col gap-2 py-3 md:flex-row md:items-center md:justify-between md:gap-4"
				>
					<p
						v-if="error"
						role="alert"
						class="text-center text-sm text-ink-red-7 md:text-left"
					>
						{{ error }}
					</p>
					<p
						v-else-if="problems.length"
						class="text-center text-sm text-ink-gray-5 md:text-left"
					>
						{{ problems[0] }}
					</p>
					<p
						v-else-if="step === 'review'"
						class="text-center text-sm text-ink-gray-5 md:text-left"
					>
						{{ finishNote }}
					</p>
					<div class="flex gap-2 md:ml-auto md:shrink-0">
						<Button
							v-if="stepIndex > 0"
							size="lg"
							class="btn-lg"
							@click="stepIndex -= 1"
						>
							Back
						</Button>
						<Button
							variant="solid"
							size="lg"
							class="btn-lg flex-1 md:min-w-44"
							:disabled="problems.length > 0"
							:loading="saving"
							@click="step === 'review' ? finish() : (stepIndex += 1)"
						>
							{{ step === "review" ? finishLabel : "Next" }}
						</Button>
					</div>
				</div>
			</div>
		</footer>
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
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import PageBody from "@/components/PageBody.vue";
import QuestionPicker from "@/components/QuestionPicker.vue";
import SelectField from "@/components/SelectField.vue";
import { isRoomy } from "@/desktop";
import { errorText, get, post } from "@/utils/api";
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
const stepIndex = ref(0);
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
const subtitle = computed(() => {
	const who = forLead ? ctx.value?.lead?.lead_name : ctx.value?.deal?.organization;
	return [who, ready.value && `step ${stepIndex.value + 1} of ${steps.value.length}`]
		.filter(Boolean)
		.join(" · ");
});
const kinds = computed(() => [
	{
		value: "gstin",
		label: "Has GSTIN",
		description: "Name and address come from the GST portal",
	},
	{
		value: "business",
		label: "Business, no GSTIN",
		description: "Unregistered: you type the address",
	},
	...(hasOption(CUSTOMER_TYPE, "individual")
		? [{ value: "individual", label: "Individual", description: "A person, not a business" }]
		: []),
]);

const existingCustomer = computed(() => gstin.customer);
const fromPortal = computed(() => kind.value === "gstin" && Boolean(gstin.registered));
const needsAddress = computed(() => kind.value !== "gstin" && !gstin.customer);
const contactValues = computed(() => contact.values);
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

const steps = computed(() => {
	const list = [{ key: "business", label: "Business" }];
	if (!existingCustomer.value) list.push({ key: "details", label: "Details" });
	const contactStep =
		(!existingCustomer.value && contactQuestions.value.length) ||
		(forLead && contact.mode === "new");
	if (contactStep) list.push({ key: "contact", label: "Contact" });
	list.push({ key: "review", label: "Review" });
	return list;
});
const step = computed(() => steps.value[Math.min(stepIndex.value, steps.value.length - 1)].key);

// the step's card on a tablet or laptop
const STEP_TITLES = {
	business: "What kind of customer is it?",
	details: "Customer details",
	contact: "Contact",
	review: "Check and finish",
};
const stepTitle = computed(() => STEP_TITLES[step.value]);
// what the lead or deal already says, to read beside the questions
const known = computed(() => {
	const from = (forLead ? ctx.value?.lead : ctx.value?.deal) || {};
	return [
		{ label: "Name", value: from.lead_name },
		{ label: "Company", value: from.organization },
		{ label: "Mobile", value: from.mobile_no },
		{ label: "Email", value: from.email },
		{ label: "GSTIN", value: from.custom_gstin || from.gstin },
	].filter((row) => row.value);
});

const canCheck = computed(() => GSTIN_FORMAT.test(normGstin(gstin.value)));
const inactive = computed(() => {
	const status = (gstin.registered?.status || "").toLowerCase();
	return Boolean(status) && status !== "active";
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
	forLead
		? flatten(ctx.value?.deal_layout).filter(
				(f) => f.reqd && !(ctx.value.deal_defaults || {})[f.fieldname]
		  )
		: []
);

const problems = computed(() => {
	const list = [];
	if (step.value === "business") {
		// a customer found by the lead's number or name needs no GSTIN
		const pickedFromLead = Boolean(gstin.customer) && !gstin.checked;
		if (pickedFromLead) return list;
		if (loadingMatches.value) list.push("Looking for matching customers…");
		else if (kind.value === "gstin") {
			if (!canCheck.value) list.push("Type the 15-character GSTIN, or pick another kind.");
			else if (gstin.checked !== normGstin(gstin.value))
				list.push("Check the GSTIN to go on.");
			else if (gstin.existing.length && !gstin.customer) list.push("Pick the customer.");
		} else if (gstin.existing.length && !gstin.customer && !gstin.newCustomer)
			list.push("Pick the customer, or “A new customer”.");
	}
	if (step.value === "details") {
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
	if (step.value === "contact") {
		for (const q of unansweredMandatory(setup.value.contact_questions, contactAnswers.value))
			list.push(`Answer “${q.label}”.`);
		if (needsEmailCode.value) list.push("Check the email with the code, or leave it out.");
	}
	if (step.value === "review")
		for (const f of dealFields.value)
			if (!dealValues[f.fieldname]) list.push(`Pick the deal's ${f.label || f.fieldname}.`);
	return list;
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
		{ label: "Mobile", value: contact.values.mobile_no },
		{ label: "Email", value: contact.values.email },
		...answerRows(contactQuestions.value, contactAnswers.value),
	].filter((row) => row.value);
	if (chosen) return existingCustomerSections(chosen, contactRows);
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
				{ label: "GSTIN", value: kind.value === "gstin" && gstin.checked },
				...answerRows(
					questions.filter((q) => !onAddress(q)),
					answers.value
				),
			].filter((row) => row.value),
		},
		{
			title: "Address",
			rows: [
				{ label: "Address", value: addressLine(address) },
				...answerRows(questions.filter(onAddress), answers.value),
			].filter((row) => row.value),
		},
		{ title: "Contact", rows: contactRows },
	].filter((part) => part.rows.length);
});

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
	return sections.filter((part) => part.rows.length);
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
	answerCustomerType();
	ready.value = true;
	// the GSTIN typed on the lead: checked straight away, so the portal's name and address fill in
	const leadGstin = forLead ? c.lead.custom_gstin : c.deal.gstin;
	if (leadGstin) {
		gstin.value = leadGstin;
		if (canCheck.value) checkGstin();
	} else if (forLead) findLeadCustomer();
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
		if (gstin.checked || gstin.existing.length) return;
		gstin.existing = rows;
		const byMobile = rows.filter((row) => row.matched_by === "mobile");
		const clear = rows.length === 1 ? rows[0] : byMobile.length === 1 ? byMobile[0] : null;
		if (clear) chooseCustomer(clear.customer);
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
		existing: [],
		customer: "",
		newCustomer: false,
		registered: null,
	});
	checkError.value = "";
}

function setKind(value) {
	if (kind.value === value) return;
	kind.value = value;
	resetCheck();
	answerCustomerType();
	if (value !== "gstin") loadMatches();
}

// No GSTIN: customers the lead may already be (its mobile number or company name).
async function loadMatches() {
	if (!forLead) return chooseCustomer("");
	loadingMatches.value = true;
	try {
		gstin.existing = await get("pranera_crm.erpnext_customer.customers_for_lead", {
			lead: props.name,
		});
		if (!gstin.existing.length) chooseCustomer("");
	} catch (e) {
		checkError.value = errorText(e, "Matching customers couldn't be looked up.");
	} finally {
		loadingMatches.value = false;
	}
}

function chooseCustomer(customer) {
	gstin.customer = customer;
	gstin.newCustomer = !customer;
	if (
		!customer &&
		kind.value !== "gstin" &&
		hasOption(GST_GATE, "no") &&
		answers.value[GST_GATE] !== "outside"
	)
		answers.value[GST_GATE] = "no";
	if (!customer) address.gstin = "";
}

async function checkGstin() {
	checking.value = true;
	checkError.value = "";
	try {
		const result = await post("sales_one.api.create.check_customer_gstin", {
			gstin: normGstin(gstin.value),
		});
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
		resetCheck();
		checkError.value = errorText(e, "The GSTIN couldn't be checked. Try again.");
	} finally {
		checking.value = false;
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
		if (gstin.checked && gstin.checked !== value) resetCheck();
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
		else if (madeDeal.value) await setUpCustomer(false);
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
	if (existingCustomer.value) {
		await post("sales_one.api.create.link_deal_customer", {
			deal: props.name,
			customer: existingCustomer.value,
		});
		toast.success("Customer linked");
		return goNext();
	}
	madeDeal.value = props.name;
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

function editAgain() {
	followUp.value = null;
	stepIndex.value = 0;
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
