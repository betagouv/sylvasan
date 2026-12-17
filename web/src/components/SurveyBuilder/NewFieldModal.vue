<script setup lang="ts">
import { ref, computed, watch, nextTick } from "vue"
import type {
  SurveyField,
  FieldWidget,
  FieldType,
  VocabularyEntry,
  Condition,
} from "@shared-types/survey"
import AutocompleteField from "@shared-components/AutocompleteField.vue"
import ConditionModalSegment from "./ConditionModalSegment.vue"
import * as z from "zod"
import { ZodError } from "zod"
import { DsfrInputGroup } from "@gouvminint/vue-dsfr"
import SelectOption from "./SelectOption.vue"
import RadioOption from "./RadioOption.vue"
import type { DsfrSelectOption } from "@gouvminint/vue-dsfr"
import CheckboxOption from "./CheckboxOption.vue"
import { typeWidgetMapping } from "./mappings"
import ChoiceCard from "./ChoiceCard.vue"
import VocabularyModal from "./VocabularyModal.vue"
import { useRootStore } from "../../stores/root"

const emit = defineEmits(["add", "edit", "close"])

const props = defineProps<{
  opened?: boolean
  payload?: SurveyField
  fieldIds?: string[] // Utilisé pour les conditions d'affichge
  allFieldIds?: string[] // Utilisé pour s'assurer que l'ID est unique
  excludeWidgets?: FieldWidget[]
}>()

const rootStore = useRootStore()

const getDefaultPayload = () =>
  props.payload ? props.payload : makeEmptyPayload()

const makeEmptyPayload = (
  type: FieldType = "string",
  widget: FieldWidget = "input",
): SurveyField => ({
  type: type,
  label: "",
  required: false,
  id: "",
  ui: {
    hint: undefined,
    placeholder: undefined,
    widget: widget,
    textarea: false,
    choices: [],
  },
  validation: {},
})

const payload = ref<SurveyField>(getDefaultPayload())

const optionsSource = ref<"manual" | "vocabulary">("manual")
const selectedVocabularyCode = ref<string>("")

const optionsSourceOptions = [
  { label: "Saisie manuelle", value: "manual" },
  { label: "Référentiel", value: "vocabulary" },
]

const vocabularySelectOptions = computed(() =>
  rootStore.vocabularies?.map((v) => ({
    text: `${v.code} — ${v.name}`,
    value: v.code,
  })),
)

const useVocabularyAutocomplete = computed(
  () => (vocabularySelectOptions.value?.length ?? 0) > 20,
)

const vocabularyAutocompleteEntries = computed(
  (): VocabularyEntry[] =>
    rootStore.vocabularies?.map((v) => ({
      code: v.code,
      label: `${v.code} — ${v.name}`,
      position: null,
    })) ?? [],
)

const vocabularyCodeModel = computed({
  get: () => selectedVocabularyCode.value,
  set: (code: string) => onVocabularyChange(code),
})

const resolvedVocabulary = computed(() =>
  selectedVocabularyCode.value
    ? rootStore.vocabularyDetails[selectedVocabularyCode.value]
    : undefined,
)

const validator = computed(() =>
  z
    .object({
      type: z.string().min(1, "Ce champ ne peut pas être vide"),
      label: z.string().min(1, "Ce champ ne peut pas être vide"),
      id: z.string().min(1, "Ce champ ne peut pas être vide"),
      validation: z
        .object({
          min: z.any().optional(),
          max: z.any().optional(),
          minLength: z.any().optional(),
          maxLength: z.any().optional(),
          pattern: z.string().optional(),
        })
        .optional(),
      condition: z.any().optional(),
    })
    .superRefine((data, ctx) => {
      // Validation que min est inférieur à max pour les champs numériques
      if (data.type === "number") {
        const min = data.validation?.min
        const max = data.validation?.max
        const minFilled = min !== undefined && min !== null && min !== ""
        const maxFilled = max !== undefined && max !== null && max !== ""
        if (minFilled && maxFilled && Number(min) >= Number(max)) {
          ctx.addIssue({
            code: "custom",
            message: "Le minimum doit être inférieur au maximum",
            path: ["validationNumericLimits"],
          })
        }
      }

      // Validation des limites de longueur pour les champs texte
      const minLen = data.validation?.minLength
      if (minLen !== undefined && minLen !== "" && minLen !== null) {
        const val = Number(minLen)
        if (!Number.isInteger(val) || val < 1) {
          ctx.addIssue({
            code: "custom",
            message: "La longueur minimale doit être un entier positif",
            path: ["validationMinLength"],
          })
        }
      }
      const maxLen = data.validation?.maxLength
      if (maxLen !== undefined && maxLen !== "" && maxLen !== null) {
        const val = Number(maxLen)
        if (!Number.isInteger(val) || val < 1) {
          ctx.addIssue({
            code: "custom",
            message: "La longueur maximale doit être un entier positif",
            path: ["validationMaxLength"],
          })
        }
      }
      const minLenFilled = minLen !== undefined && minLen !== "" && minLen !== null
      const maxLenFilled = maxLen !== undefined && maxLen !== "" && maxLen !== null
      if (minLenFilled && maxLenFilled && Number(minLen) > Number(maxLen)) {
        ctx.addIssue({
          code: "custom",
          message: "La longueur minimale doit être inférieure ou égale à la longueur maximale",
          path: ["validationStringLimits"],
        })
      }
      if (data.validation?.pattern) {
        try {
          new RegExp(data.validation.pattern)
        } catch {
          ctx.addIssue({
            code: "custom",
            message: "L'expression régulière est invalide",
            path: ["validationPattern"],
          })
        }
      }

      // Validation d'unicité de l'ID parmi tous les champs du formulaire
      const ownId = isEditMode.value ? props.payload?.id : undefined
      if (
        data.id &&
        data.id !== ownId &&
        (props.allFieldIds ?? []).includes(data.id)
      ) {
        ctx.addIssue({
          code: "custom",
          message: "Cet identifiant est déjà utilisé",
          path: ["id"],
        })
      }

      // Validation des conditions d'affichage : chaque ligne doit avoir un champ et un opérateur
      if (data.condition) {
        const rows: any[] =
          "conditions" in data.condition
            ? data.condition.conditions
            : [data.condition]
        if (rows.some((c) => !c.field || !c.operator)) {
          ctx.addIssue({
            code: "custom",
            message:
              "Chaque condition d'affichage doit avoir un champ et un opérateur renseignés",
            path: ["condition"],
          })
        }
      }
    }),
)
const formErrors = ref<any>()

const typeOptions = computed(() =>
  Object.entries(typeWidgetMapping)
    .filter(
      ([widget]) =>
        !(props.excludeWidgets ?? []).includes(widget as FieldWidget),
    )
    .map((x) => ({
      text: x[1].label,
      value: x[0],
    })),
)

const assignWidgetAndType = (option: FieldWidget) => {
  const mapping = typeWidgetMapping[option]
  if (!mapping) return
  optionsSource.value = "manual"
  selectedVocabularyCode.value = ""
  payload.value = {
    ...makeEmptyPayload(mapping.type, mapping.widget),
    ...{
      id: payload.value.id,
      label: payload.value.label,
      required: payload.value.required,
    },
  }
}

const onOptionsSourceChange = (source: string | number | boolean) => {
  optionsSource.value = source as "manual" | "vocabulary"
  if (source === "manual") {
    payload.value.vocabulary = undefined
    selectedVocabularyCode.value = ""
  } else {
    if (payload.value.ui) payload.value.ui.choices = []
  }
}

const onVocabularyChange = (code: string) => {
  selectedVocabularyCode.value = code
  payload.value.vocabulary = code || undefined
  if (code) rootStore.fetchVocabularyDetail(code)
}

const saveField = () => {
  try {
    validator.value.parse(payload.value)
    const emitValue = { ...payload.value }
    if (emitValue.validation) {
      emitValue.validation = Object.fromEntries(
        Object.entries(emitValue.validation).filter(([, v]) => v !== ""),
      ) as typeof emitValue.validation
    }
    if (isEditMode.value) {
      emit("edit", emitValue)
    } else {
      payload.value = makeEmptyPayload()
      optionsSource.value = "manual"
      selectedVocabularyCode.value = ""
      conditionSegment.value?.reset()
      emit("add", emitValue)
    }
    formErrors.value = undefined
  } catch (error) {
    console.error(error)
    if (error instanceof ZodError) formErrors.value = z.flattenError(error)
  }
}

const addOption = (option: DsfrSelectOption) => {
  if (!payload.value.ui) return
  if (!payload.value.ui.choices) {
    payload.value.ui.choices = [option]
    return
  }
  payload.value.ui.choices.push(option)
}

const removeOption = (option: DsfrSelectOption) => {
  if (!payload.value.ui?.choices) return
  payload.value.ui.choices = payload.value.ui?.choices.filter(
    (x: DsfrSelectOption) => x !== option,
  )
}

const isEditMode = computed(() => !!props.payload)

const conditionSegment = ref<InstanceType<typeof ConditionModalSegment>>()

watch(
  () => props.opened,
  async (opened) => {
    if (!opened) return
    formErrors.value = undefined
    if (props.payload) {
      payload.value = JSON.parse(JSON.stringify(props.payload))
      optionsSource.value = props.payload.vocabulary ? "vocabulary" : "manual"
      selectedVocabularyCode.value = props.payload.vocabulary ?? ""
      if (props.payload.vocabulary)
        rootStore.fetchVocabularyDetail(props.payload.vocabulary)
      await nextTick()
      conditionSegment.value?.loadCondition(props.payload.condition)
    } else {
      payload.value = makeEmptyPayload()
      optionsSource.value = "manual"
      selectedVocabularyCode.value = ""
      await nextTick()
      conditionSegment.value?.reset()
    }
  },
)

const autoFillId = () => {
  if (props.payload || payload.value.id || !payload.value.label) return
  const slug = payload.value.label
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "_")
    .replace(/^[_0-9]+/, "")
    .replace(/_+$/g, "")
  const taken = props.allFieldIds ?? []
  let suffix = Math.floor(Math.random() * 900 + 100)
  let candidate = slug ? `${slug}_${suffix}` : String(suffix)
  while (taken.includes(candidate)) {
    suffix = Math.floor(Math.random() * 900 + 100)
    candidate = slug ? `${slug}_${suffix}` : String(suffix)
  }
  payload.value.id = candidate
}

const close = () => {
  if (formErrors.value?.fieldErrors) formErrors.value.fieldErrors = undefined
  emit("close")
}

const updateCondition = (c: Condition | undefined) => {
  payload.value.condition = c
  if (formErrors.value?.fieldErrors?.condition)
    formErrors.value.fieldErrors.condition = []
}
</script>

<template>
  <DsfrModal :opened="props.opened" @close="close" size="xl">
    <div class="md:flex gap-6">
      <DsfrSelect
        @update:modelValue="(value: FieldWidget) => assignWidgetAndType(value)"
        :model-value="payload.ui?.widget ?? 'input'"
        :error-message="formErrors?.fieldErrors?.type?.[0]"
        label="Type"
        :options="typeOptions"
        :required="true"
      />
      <DsfrInputGroup :error-message="formErrors?.fieldErrors?.label?.[0]">
        <DsfrInput
          label-visible
          v-model="payload.label"
          :required="true"
          label="Titre"
          @blur="autoFillId"
        />
      </DsfrInputGroup>
      <DsfrInputGroup :error-message="formErrors?.fieldErrors?.id?.[0]">
        <DsfrInput
          label-visible
          v-model="payload.id"
          :required="true"
          label="Id du champ"
        />
      </DsfrInputGroup>
      <DsfrToggleSwitch
        v-model="payload.required"
        label="Champ obligatoire ?"
        activeText="Oui"
        inactiveText="Non"
        class="my-4"
      />
    </div>
    <hr />

    <!-- Options pour widget "input" / number -->
    <div
      class="flex flex-col gap-4"
      v-if="payload.ui?.widget === 'input' || payload.ui?.widget === 'number'"
    >
      <div class="flex gap-6">
        <DsfrInputGroup>
          <DsfrInput
            label-visible
            v-model="payload.ui.hint"
            v-if="payload.ui"
            label="Aide"
          />
        </DsfrInputGroup>
        <DsfrInputGroup>
          <DsfrInput
            label-visible
            v-model="payload.ui.placeholder"
            label="Placeholder"
          />
        </DsfrInputGroup>
        <DsfrInputGroup v-if="payload.ui.widget === 'input'">
          <DsfrInput
            label-visible
            v-model="payload.default"
            label="Valeur par défaut"
          />
        </DsfrInputGroup>
        <DsfrInputGroup v-if="payload.ui.widget === 'number'">
          <DsfrInput
            label-visible
            type="number"
            v-model="payload.default"
            label="Valeur par défaut"
          />
        </DsfrInputGroup>

        <div
          class="grow"
          v-if="payload.validation && payload.ui.widget === 'input'"
        ></div>
        <DsfrToggleSwitch
          v-if="payload.validation && payload.ui.widget === 'input'"
          label="Champ multiligne"
          activeText="Oui"
          inactiveText="Non"
          v-model="payload.ui.textarea"
        />
      </div>

      <!-- Validation longueur et format pour les champs texte -->
      <div
        v-if="payload.validation && payload.ui.widget === 'input'"
        class="flex gap-6"
      >
        <DsfrInputGroup
          :error-message="formErrors?.fieldErrors?.validationMinLength?.[0] ?? formErrors?.fieldErrors?.validationStringLimits?.[0]"
        >
          <DsfrInput
            type="number"
            v-model.number="payload.validation.minLength"
            label="Longueur minimale"
            label-visible
          />
        </DsfrInputGroup>
        <DsfrInputGroup
          :error-message="formErrors?.fieldErrors?.validationMaxLength?.[0]"
        >
          <DsfrInput
            type="number"
            v-model.number="payload.validation.maxLength"
            label="Longueur maximale"
            label-visible
          />
        </DsfrInputGroup>
        <DsfrInputGroup
          class="grow"
          :error-message="formErrors?.fieldErrors?.validationPattern?.[0]"
        >
          <DsfrInput
            v-model="payload.validation.pattern"
            label="Format (expression régulière)"
            label-visible
            placeholder="ex: ^[0-9]{5}$"
          />
        </DsfrInputGroup>
      </div>

      <!-- Validation min/max pour les chiffres -->
      <div v-if="payload.validation && payload.ui.widget === 'number'">
        <DsfrInputGroup
          :error-message="formErrors?.fieldErrors?.validationNumericLimits?.[0]"
        >
          <div class="flex gap-4">
            <div>
              <DsfrInput
                type="number"
                v-model="payload.validation.min"
                label="Valeur minimale"
                label-visible
              />
            </div>
            <div>
              <DsfrInput
                type="number"
                v-model="payload.validation.max"
                label="Valeur maximale"
                label-visible
              />
            </div>
            <div>
              <DsfrRadioButtonSet
                :options="[
                  { label: 'Nombre réel', value: 'float' },
                  { label: 'Nombre entier', value: 'integer' },
                ]"
                name="radio-number-type"
                v-model="payload.validation.numberType"
              />
            </div>
          </div>
        </DsfrInputGroup>
      </div>
    </div>

    <div v-else-if="payload.ui?.widget === 'select'">
      <h6 class="fr-text--md mb-0!">Options</h6>
      <div class="flex gap-4 items-end mb-2">
        <DsfrRadioButtonSet
          name="options-source-select"
          :options="optionsSourceOptions"
          :model-value="optionsSource"
          :inline="true"
          @update:model-value="onOptionsSourceChange"
          class="mb-4"
        />
        <div class="grow"></div>
        <DsfrInputGroup>
          <DsfrInput
            label-visible
            v-model="payload.ui.unselectedText"
            label="Texte option vide"
          />
        </DsfrInputGroup>
        <DsfrInputGroup>
          <DsfrInput
            label-visible
            v-model="payload.default"
            label="Valeur par défaut"
            hint="Utilisez le valeur de l'option souhaitée"
          />
        </DsfrInputGroup>
        <div class="grow"></div>
      </div>
      <div
        v-if="optionsSource === 'vocabulary'"
        class="flex items-center gap-2"
      >
        <AutocompleteField
          v-if="useVocabularyAutocomplete"
          class="max-w-lg grow"
          label="Référentiel"
          :entries="vocabularyAutocompleteEntries"
          v-model="vocabularyCodeModel"
        />
        <DsfrSelect
          v-else
          class="max-w-lg grow"
          label="Référentiel"
          :options="vocabularySelectOptions"
          :model-value="selectedVocabularyCode"
          @update:model-value="onVocabularyChange"
        />
        <VocabularyModal
          v-if="resolvedVocabulary"
          :vocabulary="resolvedVocabulary"
          class="ml-4 mt-2"
        />
      </div>
      <template v-else>
        <div v-if="payload.ui.choices" class="grid grid-cols grid-cols-3 gap-4">
          <ChoiceCard
            v-for="choice in payload.ui.choices"
            :key="`choice-${choice.value}`"
            class="col-span-1 p-2 border border-slate-300 flex items-center gap-4"
            :choice="choice"
            @delete="removeOption(choice)"
          />
        </div>
        <SelectOption class="mt-4" @add="addOption" />
      </template>
    </div>

    <div v-else-if="payload.ui?.widget === 'autocomplete'">
      <h6 class="fr-text--md mb-0!">Options</h6>
      <div class="flex gap-4 items-end">
        <DsfrRadioButtonSet
          name="options-source-autocomplete"
          :options="optionsSourceOptions"
          :model-value="optionsSource"
          :inline="true"
          @update:model-value="onOptionsSourceChange"
          class="mb-4"
        />
        <div class="grow"></div>
        <DsfrInputGroup>
          <DsfrInput
            label-visible
            v-model="payload.ui.placeholder"
            label="Placeholder"
          />
        </DsfrInputGroup>
        <DsfrInputGroup>
          <DsfrInput
            label-visible
            v-model="payload.default"
            label="Valeur par défaut"
            hint="Utilisez le valeur de l'option souhaitée"
          />
        </DsfrInputGroup>
        <div class="grow"></div>
      </div>
      <div
        v-if="optionsSource === 'vocabulary'"
        class="flex items-center gap-2"
      >
        <AutocompleteField
          v-if="useVocabularyAutocomplete"
          class="max-w-lg grow"
          label="Référentiel"
          :entries="vocabularyAutocompleteEntries"
          v-model="vocabularyCodeModel"
        />
        <DsfrSelect
          v-else
          class="max-w-lg grow"
          label="Référentiel"
          :options="vocabularySelectOptions"
          :model-value="selectedVocabularyCode"
          @update:model-value="onVocabularyChange"
        />
        <VocabularyModal
          v-if="resolvedVocabulary"
          :vocabulary="resolvedVocabulary"
          class="ml-4 mt-2"
        />
      </div>
      <template v-else>
        <div v-if="payload.ui.choices" class="grid grid-cols grid-cols-3 gap-4">
          <ChoiceCard
            v-for="choice in payload.ui.choices"
            :key="`choice-${choice.value}`"
            class="col-span-1 p-2 border border-slate-300 flex items-center gap-4"
            :choice="choice"
            @delete="removeOption(choice)"
          />
        </div>
        <SelectOption class="mt-4" @add="addOption" />
      </template>
    </div>

    <div v-else-if="payload.ui?.widget === 'checkboxes'">
      <h6 class="fr-text--md">Options</h6>
      <div v-if="payload.ui.choices" class="grid grid-cols grid-cols-3 gap-4">
        <ChoiceCard
          v-for="choice in payload.ui.choices"
          :key="`checkbox-choice-${choice.value}`"
          class="col-span-1 p-2 border border-slate-300 flex items-center gap-4"
          :choice="choice"
          @delete="removeOption(choice)"
        />
      </div>
      <CheckboxOption class="mt-4" @add="addOption" />
    </div>

    <div
      v-else-if="payload.ui?.widget === 'switch'"
      class="flex gap-4 items-end switch-fields"
    >
      <!-- TODO : automatically add ID et nom, verifier à quoi ils servent -->
      <DsfrInputGroup>
        <DsfrInput
          label-visible
          v-model="payload.ui.hint"
          v-if="payload.ui"
          label="Aide"
        />
      </DsfrInputGroup>
      <DsfrInputGroup>
        <DsfrInput
          label-visible
          v-model="payload.ui.activeText"
          label="Text actif"
          hint="Texte à afficher lorsqu'il est activé"
        />
      </DsfrInputGroup>
      <DsfrInputGroup>
        <DsfrInput
          label-visible
          v-model="payload.ui.inactiveText"
          label="Text inactif"
          hint="Texte à afficher lorsqu'il est desactivé"
        />
      </DsfrInputGroup>
    </div>

    <div v-else-if="payload.ui?.widget === 'radio'">
      <h6>Options</h6>
      <div class="flex gap-4 items-end mb-2">
        <DsfrRadioButtonSet
          name="options-source-radio"
          :options="optionsSourceOptions"
          :model-value="optionsSource"
          :inline="true"
          @update:model-value="onOptionsSourceChange"
          class="mb-4"
        />
        <div class="grow"></div>
        <DsfrInputGroup>
          <DsfrInput
            label-visible
            v-model="payload.default"
            label="Valeur par défaut"
            hint="Utilisez le valeur de l'option souhaitée"
          />
        </DsfrInputGroup>
      </div>

      <div
        v-if="optionsSource === 'vocabulary'"
        class="flex items-center gap-2"
      >
        <AutocompleteField
          v-if="useVocabularyAutocomplete"
          class="max-w-lg grow"
          label="Référentiel"
          :entries="vocabularyAutocompleteEntries"
          v-model="vocabularyCodeModel"
        />
        <DsfrSelect
          v-else
          class="max-w-lg grow"
          label="Référentiel"
          :options="vocabularySelectOptions"
          :model-value="selectedVocabularyCode"
          @update:model-value="onVocabularyChange"
        />
        <VocabularyModal
          v-if="resolvedVocabulary"
          :vocabulary="resolvedVocabulary"
          class="ml-4 mt-2"
        />
      </div>
      <template v-else>
        <div v-if="payload.ui.choices" class="grid grid-cols grid-cols-3 gap-4">
          <ChoiceCard
            v-for="choice in payload.ui.choices"
            :key="`choice-${choice.value}`"
            class="col-span-1 p-2 border border-slate-300 flex items-center gap-4"
            :choice="choice"
            @delete="removeOption(choice)"
          />
        </div>
        <RadioOption class="mt-4" @add="addOption" />
      </template>
    </div>

    <div class="flex gap-6" v-else-if="payload.ui?.widget === 'date'">
      <DsfrInputGroup>
        <DsfrInput
          label-visible
          v-model="payload.ui.hint"
          v-if="payload.ui"
          label="Aide"
        />
      </DsfrInputGroup>
      <div v-if="payload.validation">
        <DsfrInput
          type="date"
          v-model="payload.validation.min"
          label="Valeur minimale"
          label-visible
        />
      </div>
      <div v-if="payload.validation">
        <DsfrInput
          type="date"
          v-model="payload.validation.max"
          label="Valeur maximale"
          label-visible
        />
      </div>
      <div>
        <DsfrToggleSwitch
          label="Préremplir à la date de remplissage"
          hint="La valeur par défaut serait celle de la journée où la réponse est remplie"
          name="today-default"
          :model-value="payload.default === 'today'"
          @update:modelValue="
            (val: boolean) => (payload.default = val ? 'today' : undefined)
          "
        />
      </div>
    </div>

    <div v-else-if="payload.ui?.widget === 'array'">
      <div class="flex gap-6">
        <DsfrInputGroup>
          <DsfrInput
            label-visible
            v-model="payload.ui.addLabel"
            v-if="payload.ui"
            placeholder="Ajouter un élément"
            label="Titre du bouton pour l'ajout"
          />
        </DsfrInputGroup>
        <DsfrInputGroup>
          <DsfrInput
            type="number"
            v-model="payload.validation.minItems"
            label="No. min d'éléments"
            label-visible
            v-if="payload.validation"
          />
        </DsfrInputGroup>
        <DsfrInputGroup>
          <DsfrInput
            type="number"
            v-model="payload.validation.maxItems"
            label="No. max d'éléments"
            label-visible
            v-if="payload.validation"
          />
        </DsfrInputGroup>
      </div>
      <DsfrHighlight
        class="ml-0!"
        text="Vous pourrez ajouter des champs de l'objet par la suite"
      />
    </div>

    <div v-else-if="payload.ui?.widget === 'map'">
      <DsfrInputGroup>
        <DsfrInput
          label-visible
          v-model="payload.ui.hint"
          v-if="payload.ui"
          label="Aide"
          class="max-w-xs"
        />
      </DsfrInputGroup>
    </div>

    <div v-else-if="payload.ui?.widget === 'image'">
      <div class="flex gap-8">
        <DsfrInputGroup>
          <DsfrInput
            label-visible
            v-model="payload.ui.hint"
            v-if="payload.ui"
            label="Aide"
            class="max-w-xs"
          />
        </DsfrInputGroup>
        <DsfrInputGroup>
          <DsfrInput
            type="number"
            v-model="payload.validation.maxItems"
            label="No. max d'éléments"
            label-visible
            v-if="payload.validation"
            placeholder="5"
          />
        </DsfrInputGroup>
      </div>
    </div>

    <div v-else-if="payload.ui?.widget === 'object'">
      <DsfrHighlight
        class="ml-0!"
        text="Vous pourrez ajouter des champs a l'intérieur de l'objet par la suite"
      />
    </div>

    <!-- Pas encore gérés -->
    <div v-else>
      <DsfrNotice type="warning" title="Pas encore disponible" />
    </div>

    <!-- Affichage conditionnel -->
    <hr class="mt-4!" />

    <ConditionModalSegment
      ref="conditionSegment"
      :field-ids="props.fieldIds?.filter?.((id) => id !== payload.id)"
      :error="formErrors?.fieldErrors?.condition?.[0]"
      @update:model-value="updateCondition"
    />

    <!-- Footer -->
    <template v-slot:footer>
      <div class="flex justify-end w-full">
        <DsfrButton
          :label="isEditMode ? 'Modifier' : 'Ajouter'"
          @click="saveField"
        />
      </div>
    </template>
  </DsfrModal>
</template>

<style scoped>
.switch-fields :deep(.fr-input-group) {
  margin-bottom: 0;
}
</style>
