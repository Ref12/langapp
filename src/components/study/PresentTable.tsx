import { PERSONS, cellsOfTable, parseClass, spanish, splitLemma } from '../../core/forms/es'

/** The present table of a Spanish verb, as the pack stores it (the forms in table order: yo, tú, él, nosotros, ustedes, vosotros) with the gerund and the two A1 constructions. vosotros is marked Spain and is for recognition only. */
export function PresentTable({ lemma, forms, cl, gerund, open = false }: { lemma: string; forms: readonly string[]; cl?: string; gerund?: string; open?: boolean }) {
  const cells = cellsOfTable(forms.length)
  const rows = cells.map((cell, index) => ({ cell, form: forms[index], person: PERSONS.find((item: { id: string }) => item.id === cell)! }))
  const parsed = cl ? parseClass(cl) : undefined
  const base = splitLemma(lemma).base
  const near = parsed && cells.length === 6 ? spanish.construction('ir-a', lemma, parsed.classes, '1s', parsed.group) : null
  const now = parsed && cells.length === 6 ? spanish.construction('estar-gerund', lemma, parsed.classes, '1s', parsed.group) : null
  return <details className="word-forms present-table" data-assistant-exclude open={open}>
    <summary>Present tense</summary>
    <div className="forms-scroll"><table className="forms-table">
      <thead><tr><th scope="col">Person</th><th scope="col">{lemma}</th></tr></thead>
      <tbody>{rows.map(({ cell, form, person }) => <tr key={cell} data-person={cell} className={person.drilled ? undefined : 'forms-later'}>
        <th scope="row">{person.pronoun}{person.region && <span className="tag region-tag">{person.region}</span>}</th>
        <td><span lang="es">{form}</span>{!person.drilled && <span className="small muted"> (recognition only)</span>}</td>
      </tr>)}</tbody>
    </table></div>
    <p className="small muted forms-note">{gerund && <>Gerund: <span lang="es">{gerund}</span>. </>}{near && now && <>Going to: <span lang="es">{near}</span>. Happening now: <span lang="es">{now}</span>.</>}{!gerund && !near && base !== lemma ? '' : ''}</p>
  </details>
}
