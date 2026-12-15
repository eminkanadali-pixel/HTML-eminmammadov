<script setup lang="ts">
import { onMounted, ref } from "vue";
import {
  getNotificationSettings,
  getSystemInfo,
  saveNotificationSettings,
  type SystemInfo,
} from "@/api/client";
import { STATIC_MODE } from "@/api/static";
import { TABS } from "@/lib/tabs";
import { showToast } from "@/composables/useToast";
import {
  THEME_ACCENTS,
  useDensity,
  useTheme,
  type ThemeAccent,
  type ThemeMode,
} from "@/composables/useUi";
import { useSettings, type ItemsViewMode } from "@/composables/useSettings";
import BaseButton from "@/components/ui/BaseButton.vue";
import BaseSelect from "@/components/ui/BaseSelect.vue";
import BaseToggle from "@/components/ui/BaseToggle.vue";
import BaseInput from "@/components/ui/BaseInput.vue";

const isStatic = STATIC_MODE;
const { mode, accent, setMode, setAccent } = useTheme();
const { density, set: setDensity } = useDensity();
const settings = useSettings();

const keywordsText = ref("");
const notifyLoading = ref(false);
const notifyError = ref("");
const notifySaving = ref(false);
const systemInfo = ref<SystemInfo | null>(null);

const THEME_MODES: { value: ThemeMode; label: string }[] = [
  { value: "light", label: "İşıqlı" },
  { value: "dark", label: "Qaranlıq" },
  { value: "system", label: "Sistem" },
];
const ACCENT_LABELS: Record<ThemeAccent, string> = {
  violet: "Bənövşəyi",
  ocean: "Okean",
  emerald: "Zümrüd",
  amber: "Kəhrəba",
  rose: "Çəhrayı",
};
const VIEW_OPTIONS: { value: ItemsViewMode; label: string }[] = [
  { value: "cards", label: "Kart görünüşü" },
  { value: "table", label: "Cədvəl görünüşü" },
  { value: "compact", label: "Sıx siyahı" },
];
const START_OPTIONS = TABS.map((tab) => ({ value: tab.id, label: tab.label }));

function loadNotify() {
  if (isStatic) return;
  notifyLoading.value = true;
  notifyError.value = "";
  getNotificationSettings()
    .then((data) => {
      keywordsText.value = (data.keywords || []).join(", ");
    })
    .catch((cause) => {
      notifyError.value = cause instanceof Error ? cause.message : "Yüklənmədi";
    })
    .finally(() => {
      notifyLoading.value = false;
    });
}

function splitKeywords(): string[] {
  return keywordsText.value
    .split(/[,\n;]+/)
    .map((part) => part.trim())
    .filter(Boolean);
}

async function saveNotify() {
  if (notifySaving.value) return;
  notifySaving.value = true;
  notifyError.value = "";
  try {
    const data = await saveNotificationSettings(splitKeywords());
    keywordsText.value = (data.keywords || []).join(", ");
    showToast("Bildiriş açar sözləri saxlanıldı", { type: "success" });
  } catch (cause) {
    notifyError.value = cause instanceof Error ? cause.message : "Saxlanmadı";
  } finally {
    notifySaving.value = false;
  }
}

function setStart(tab: string) {
  settings.setStartTab(tab);
  showToast("İlkin səhifə seçildi", { type: "success" });
}

function setAnimations(value: boolean) {
  settings.setAnimations(value);
}

onMounted(() => {
  settings.init();
  loadNotify();
  if (!isStatic) {
    getSystemInfo()
      .then((info) => {
        systemInfo.value = info;
      })
      .catch(() => {
        systemInfo.value = null;
      });
  }
});
</script>

<template>
  <section class="settings-view">
    <div class="section-head">
      <div>
        <span class="eyebrow">ŞƏXSİ AYARLAR</span>
        <h2>Ayarlar</h2>
      </div>
    </div>

    <div class="settings-grid">
      <div class="panel settings-panel">
        <h3>Görünüş</h3>
        <div class="setting-row">
          <div>
            <b>Tema rejimi</b>
            <small>İşıqlı, qaranlıq və ya sistem temasına uyğun.</small>
          </div>
          <div class="segmented" role="group" aria-label="Tema rejimi">
            <button
              v-for="option in THEME_MODES"
              :key="option.value"
              type="button"
              class="seg-btn"
              :class="{ on: mode === option.value }"
              :aria-pressed="mode === option.value"
              @click="setMode(option.value)"
            >
              {{ option.label }}
            </button>
          </div>
        </div>
        <div class="setting-row">
          <div>
            <b>Vurğu rəngi</b>
            <small>Düymə və aktiv elementlərin rəngi.</small>
          </div>
          <div class="accent-swatches" role="group" aria-label="Vurğu rəngi">
            <button
              v-for="name in THEME_ACCENTS"
              :key="name"
              type="button"
              class="accent-swatch"
              :class="[`sw-${name}`, { on: accent === name }]"
              :title="ACCENT_LABELS[name]"
              :aria-label="ACCENT_LABELS[name]"
              :aria-pressed="accent === name"
              @click="setAccent(name)"
            />
          </div>
        </div>
        <div class="setting-row">
          <div>
            <b>Sıxlıq rejimi</b>
            <small>Kompakt rejimdə daha çox məlumat ekrana sığır.</small>
          </div>
          <div class="segmented" role="group" aria-label="Sıxlıq rejimi">
            <button
              type="button"
              class="seg-btn"
              :class="{ on: density === 'comfortable' }"
              :aria-pressed="density === 'comfortable'"
              @click="setDensity('comfortable')"
            >
              Geniş
            </button>
            <button
              type="button"
              class="seg-btn"
              :class="{ on: density === 'compact' }"
              :aria-pressed="density === 'compact'"
              @click="setDensity('compact')"
            >
              Sıx
            </button>
          </div>
        </div>
        <div class="setting-row">
          <div>
            <b>Animasiyalar</b>
            <small>Keçid və hərəkət effektlərini söndürə bilərsiniz.</small>
          </div>
          <BaseToggle
            :model-value="settings.animations.value"
            label="Animasiyalar"
            @update:model-value="setAnimations"
          />
        </div>
      </div>

      <div class="panel settings-panel">
        <h3>İş axını</h3>
        <div class="setting-row">
          <div>
            <b>İlkin açılan səhifə</b>
            <small>URL-də hash olmadıqda açılacaq bölmə.</small>
          </div>
          <div class="setting-control">
            <BaseSelect
              :model-value="settings.startTab.value"
              :options="START_OPTIONS"
              label="İlkin səhifə"
              @update:model-value="setStart"
            />
          </div>
        </div>
        <div class="setting-row">
          <div>
            <b>Elanların ilkin görünüşü</b>
            <small>Elanlar bölməsi ilk açılanda hansı görünüş olsun.</small>
          </div>
          <div class="segmented" role="group" aria-label="Elan görünüşü">
            <button
              v-for="option in VIEW_OPTIONS"
              :key="option.value"
              type="button"
              class="seg-btn"
              :class="{ on: settings.itemsView.value === option.value }"
              :aria-pressed="settings.itemsView.value === option.value"
              @click="settings.setItemsView(option.value)"
            >
              {{ option.label }}
            </button>
          </div>
        </div>
      </div>

      <div class="panel settings-panel">
        <h3>Telegram bildirişləri</h3>
        <p class="note">
          Yeni elanlar üçün açar söz filtri. Vergüllə ayırın; yalnız uyğun elanlar göndərilir.
        </p>
        <p v-if="isStatic" class="note">
          Bildiriş ayarları yalnız lokal tətbiqin bildiriş skriptləri üçün nəzərdə tutulub.
        </p>
        <template v-else>
          <p v-if="notifyLoading" class="note">Yüklənir…</p>
          <template v-else>
            <BaseInput
              :model-value="keywordsText"
              label="Açar sözlər"
              placeholder="python, remote, scholarship"
              :error="notifyError"
              @update:model-value="keywordsText = $event"
            />
            <div class="ai-actions">
              <BaseButton
                size="sm"
                variant="primary"
                icon="check"
                :loading="notifySaving"
                @click="saveNotify"
              >
                Yadda saxla
              </BaseButton>
            </div>
          </template>
        </template>
      </div>

      <div class="panel settings-panel">
        <h3>Sistem</h3>
        <p class="note">
          Şəxsi Köməkçi 2.0 ·
          {{ isStatic ? "Statik (GitHub Pages) rejimi" : "Lokal server rejimi" }}
        </p>
        <template v-if="systemInfo">
          <div class="mini-stats">
            <span
              ><b>v{{ systemInfo.version }}</b> versiya</span
            >
            <span
              ><b>{{ systemInfo.migration_version }}</b> DB migrasiyası</span
            >
            <span
              ><b>{{ systemInfo.python }}</b> Python</span
            >
            <span
              ><b>{{ systemInfo.backups.length }}</b> yedək</span
            >
          </div>
          <p class="note">Yedək qovluğu: {{ systemInfo.backup_dir }}</p>
        </template>
        <p v-else-if="!isStatic" class="note">Sistem məlumatı əlçatan deyil.</p>
      </div>
    </div>
  </section>
</template>
