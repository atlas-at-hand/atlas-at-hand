// What the atlas is, and where to correct it, help with it and read its code. NOTICE.md asks for the credit with its link.
import { t } from '../i18n';

export const REPOSITORY = 'https://github.com/atlas-at-hand/atlas-at-hand';

/** The correction form, with the reader's place on the map in its first field. */
export function correctionLink(here: string): string {
  return `${REPOSITORY}/issues/new?template=correction.yml&where=${encodeURIComponent(here)}`;
}

export function About() {
  return (
    <details className="layers about">
      <summary>{t('about')}</summary>
      <p>{t('aboutText')}</p>
      <ul>
        <li>
          <a href={correctionLink(location.href)} target="_blank" rel="noreferrer"
            onClick={(event) => { event.currentTarget.href = correctionLink(location.href); }}>{t('aboutCorrect')}</a>
        </li>
        <li><a href={`${REPOSITORY}/blob/main/CONTRIBUTING.md`} target="_blank" rel="noreferrer">{t('aboutContribute')}</a></li>
        <li><a href={REPOSITORY} target="_blank" rel="noreferrer">{t('aboutSource')}</a></li>
        <li><a href={`${REPOSITORY}/blob/main/PRIVACY.md`} target="_blank" rel="noreferrer">{t('aboutPrivacy')}</a></li>
      </ul>
      <p className="credit">{t('aboutCredit')} {t('aboutLicence')}</p>
    </details>
  );
}
