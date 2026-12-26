# CommCare Form Pattern Library

Four small XForms that each show one pattern that comes up again and again in humanitarian monitoring forms, and a checker that catches common mistakes before a form is uploaded. The forms are generic: no project, place or staff names. They pass ODK Validate, which uses the same JavaRosa engine as CommCare, and they can be uploaded to CommCare HQ through the form source editor.

## The patterns

| Form | Pattern | What to copy |
| --- | --- | --- |
| `01-consent-and-skip-logic.xml` | Consent gate and skip logic | Every question after consent carries `relevant="/data/consent = 'yes'"`, so nothing is recorded without consent. Follow-up questions depend on earlier answers, and an "Other" text box appears only when "Other" is ticked, using `selected()` |
| `02-enumerator-from-user-profile.xml` | Enumerator details filled in automatically | The username comes from the session, and the display name and site come from custom user data (`session/user/data/full_name`, `session/user/data/site`). Names are kept in the user profile, so the form never needs a list of staff names written into it and does not change when staff change |
| `03-calculated-and-checked-fields.xml` | Calculated, read-only and checked fields | Week of the month, month and a period label are calculated from the report date. The total is calculated from women, girls, men and boys and shown read-only. The report date cannot be in the future, counts cannot be negative, and "of these" figures cannot exceed the total |
| `04-case-follow-up.xml` | Longitudinal case follow-up | Earlier values are read from the case (`casedb`) and shown before new questions. A changed amount triggers a prompt to check with the respondent. A `case` block updates the visit count, the last visit date, the last amount and a follow-up flag |

## Checking a form

```
python check-forms.py forms/*.xml
```

The checker needs only Python 3. For each form it reports:

- binds for nodes that do not exist;
- questions with no bind or pointing at a missing node;
- `/data/...` paths in `relevant`, `calculate`, `constraint` or `output` that do not exist;
- comparisons with a value that is not one of the question's choices, such as `= 'yse'`;
- duplicate choice values.

It exits with code 1 if anything is wrong, so it can run before every upload. It complements the validator on the server, which checks the XPath itself.

To run ODK Validate too, install pyxform (`pip install pyxform`, which ships the validator) and run:

```
java -jar <pyxform folder>/validators/odk_validate/bin/ODK_Validate.jar forms/04-case-follow-up.xml
```

## Using a pattern in CommCare

1. Create a form in your application and open **Edit source XML**.
2. Copy in the instance nodes, binds and body controls you need, renaming the nodes to fit your form.
3. For form 02, add `full_name` and `site` as custom user data fields under **Users > Edit user fields**.
4. For form 04, register the form as a follow-up form on your case type so the case ID is in the session.
5. Test in the web preview before deploying to phones.

## Licence and citation

Released under the MIT License. Citation details are in `CITATION.cff`.
