// The ways into the atlas's stories, as World at War's row of dropdowns: a city, a war, a country or a commander,
// each a list of its own that typing filters, showing the one on the map.

import { useMemo } from 'react';
import { formatSpan, formatYear } from '../chronology';
import { countryName, eraLabels, locale, type MessageKey, t } from '../i18n';
import type { CommanderEntry } from '../regions/timeline';
import { inUse, type Route } from '../roads/roads';
import type { HappeningEntry } from '../happenings/happenings';
import type { Story } from '../state/mapState';
import { type WarEntry, warsIn } from '../wars/wars';
import { happeningGroups } from './HappeningPanel';
import { Picker, type PickerGroup, type PickerOption } from './Picker';
import { goodsOf, routeYears, stepCount, warYears } from './words';

export interface CityChoice {
  id: string;
  name: string;
  about: string;
}

interface ExploreProps {
  cities: readonly CityChoice[];
  /** The city the map is in. */
  city: string | null;
  onCity: (id: string) => void;
  onLeaveCity: () => void;
  /** Null until loaded, which opening the list of wars or countries asks for. */
  wars: readonly WarEntry[] | null;
  onWantWars: () => void;
  year: number;
  /** Null until the timeline's index has loaded, which opening the list asks for, or with no wars in the release. */
  countries: readonly string[] | null;
  regions: Record<string, string> | undefined;
  commanders: readonly CommanderEntry[] | null;
  /** Whether the release has wars, and so countries and commanders to follow. */
  hasWars: boolean;
  /** Null until the layer of trade routes is on and has loaded. */
  routes: readonly Route[] | null;
  /** The id of the one that is shown before the others. */
  route: string | null;
  onRoute: (id: string) => void;
  onLeaveRoute: () => void;
  /** Null until the layer of happenings is on and has loaded. */
  happenings: readonly HappeningEntry[] | null;
  story: Story | null;
  onOpen: (story: Story) => void;
  onClose: () => void;
}

const count = (n: number) => n.toLocaleString(locale);
const REGIONS = ['europe', 'westernAsia', 'centralAsia', 'southernAsia', 'easternAsia', 'southeastAsia', 'northernAfrica', 'subSaharanAfrica', 'northernAmerica', 'latinAmerica', 'oceania'];

export function Explore(props: ExploreProps) {
  const { cities, city, onCity, onLeaveCity, wars, onWantWars, year, countries, regions, commanders, hasWars, routes, route, onRoute, onLeaveRoute, happenings, story, onOpen, onClose } = props;
  const chosen = (kind: Story['kind']) => (story?.kind === kind ? story.id : null);

  const cityGroups = useMemo((): PickerGroup[] => [{ options: cities.map(({ id, name, about }) => ({ key: id, text: name, detail: about })) }], [cities]);

  const now = useMemo(() => (wars ? warsIn(wars, year) : []), [wars, year]);
  const war = chosen('war');
  const warGroups = useMemo((): PickerGroup[] => {
    if (!wars) return [];
    const option = (war: WarEntry): PickerOption => ({ key: war.id, text: war.name, detail: `${warYears(war)}, ${stepCount(war.steps)}` });
    const shown = new Set(now.map(({ id }) => id));
    // The year's wars first. The others are found by typing, so that the list stays short.
    const others = [...wars.filter(({ id }) => !shown.has(id))].sort((a, b) => a.start - b.start);
    return [
      { label: t('exploreInYear', { year: formatYear(year, locale, eraLabels) }), options: now.map(option) },
      // The war on the map is listed with the year's, so that the field can name it.
      ...(war !== null && !shown.has(war) ? [{ options: others.filter(({ id }) => id === war).map(option) }] : []),
      { label: t('exploreOtherWars'), options: others.map(option), onlyFound: true },
    ];
  }, [wars, now, year, war]);

  const countryGroups = useMemo((): PickerGroup[] => {
    if (!countries) return [];
    const many = new Map<string, number>();
    for (const war of wars ?? []) for (const code of war.countries) many.set(code, (many.get(code) ?? 0) + 1);
    const option = (code: string): PickerOption => {
      const n = many.get(code);
      return { key: code, text: countryName(code), detail: n === undefined ? undefined : t(n === 1 ? 'exploreOneWar' : 'exploreWars', { count: count(n) }) };
    };
    const byName = (a: PickerOption, b: PickerOption) => a.text.localeCompare(b.text, locale);
    // By World at War's regions where the release has them, as World at War lists them.
    if (!regions) return [{ options: [...countries.map(option)].sort(byName) }];
    const region = (code: string) => (REGIONS.includes(regions[code] ?? '') ? regions[code]! : 'other');
    return [...REGIONS, 'other']
      .map((key) => ({ label: t(`region.${key}` as MessageKey), options: countries.filter((code) => region(code) === key).map(option).sort(byName) }))
      .filter(({ options }) => options.length > 0);
  }, [countries, regions, wars]);

  const commanderGroups = useMemo((): PickerGroup[] => (!commanders ? [] : [{
    options: [...commanders].sort((a, b) => a.born - b.born).map(({ id, name, born, died }) => ({
      key: id, text: name, detail: formatSpan(born, died, { locale, eraLabels, today: '', circa: String }),
    })),
  }]), [commanders]);

  const routeGroups = useMemo((): PickerGroup[] => {
    const option = (found: Route): PickerOption =>
      ({ key: found.id, text: found.name, detail: `${routeYears(...found.years)}. ${goodsOf(found)}` });
    const by = [...(routes ?? [])].sort((a, b) => a.name.localeCompare(b.name, locale));
    const used = by.filter((found) => inUse(found, year));
    return [
      { label: t('exploreInYear', { year: formatYear(year, locale, eraLabels) }), options: used.map(option) },
      { label: t('exploreOtherRoutes'), options: by.filter((found) => !used.includes(found)).map(option) },
    ];
  }, [routes, year]);

  const told = useMemo(() => happeningGroups(happenings ?? []), [happenings]);

  const leave = () => onClose();
  return (
    <section className="explore" aria-label={t('explore')}>
      {cities.length > 0 && (
        <Picker
          label={t('exploreCity')}
          placeholder={t('exploreAllCities', { count: count(cities.length) })}
          groups={cityGroups}
          value={city}
          onPick={({ key }) => onCity(key)}
          onClear={onLeaveCity}
          testId="city-picker"
        />
      )}
      {happenings && happenings.length > 0 && (
        <Picker
          label={t('exploreHappening')}
          placeholder={t('exploreAllHappenings', { count: count(happenings.length) })}
          groups={told}
          value={chosen('happening')}
          onPick={({ key }) => onOpen({ kind: 'happening', id: key, step: 0 })}
          onClear={leave}
          testId="happening-picker"
        />
      )}
      {routes && routes.length > 0 && (
        <Picker
          label={t('exploreRoute')}
          placeholder={t('exploreAllRoutes', { count: count(routes.length) })}
          groups={routeGroups}
          value={route}
          onPick={({ key }) => onRoute(key)}
          onClear={onLeaveRoute}
          testId="route-picker"
        />
      )}
      <Picker
        label={t('exploreWar')}
        placeholder={!wars ? t('exploreAllWars') : now.length === 0 ? t('exploreNoWarsIn', { year: formatYear(year, locale, eraLabels) })
          : t(now.length === 1 ? 'exploreOneWarIn' : 'exploreWarsInYear', { count: count(now.length), year: formatYear(year, locale, eraLabels) })}
        groups={warGroups}
        value={war}
        onPick={({ key }) => onOpen({ kind: 'war', id: key, step: 0 })}
        onClear={leave}
        onOpen={onWantWars}
        hint={!wars ? t('warsLoading') : now.length === 0 ? `${t('warsNone')} ${t('exploreTypeWar', { count: count(wars.length) })}` : t('exploreTypeWar', { count: count(wars.length) })}
        testId="war-picker"
      />
      {hasWars && (
        <Picker
          label={t('exploreCountry')}
          placeholder={countries ? t('exploreAllCountries', { count: count(countries.length) }) : t('exploreCountries')}
          groups={countryGroups}
          value={chosen('country')}
          onPick={({ key }) => onOpen({ kind: 'country', id: key, step: null })}
          onClear={leave}
          onOpen={onWantWars}
          hint={countries ? undefined : t('exploreLoading')}
          testId="country-picker"
        />
      )}
      {hasWars && (
        <Picker
          label={t('exploreCommander')}
          placeholder={commanders ? t('exploreAllCommanders', { count: count(commanders.length) }) : t('exploreCommanders')}
          groups={commanderGroups}
          value={chosen('commander')}
          onPick={({ key }) => onOpen({ kind: 'commander', id: key, step: null })}
          onClear={leave}
          onOpen={onWantWars}
          hint={commanders ? undefined : t('exploreLoading')}
          testId="commander-picker"
        />
      )}
    </section>
  );
}
