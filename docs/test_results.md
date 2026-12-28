# Test results

Written by `run_tests.py` on 28 Dec 2026, 02:51 with model `ollama:gemma3:4b`. Real PostgreSQL and MongoDB, mock customers.

| Case | Customer behaviour | Result | Decision |
|---|---|---|---|
| 1 | Presses 7 | PASS | Customer confirmed and gave all details |
| 1b | Presses 7 three times | PASS | 3 wrong keys, so the wish is unknown and the place is kept |
| 2 | Does not answer | PASS | No answer after 2 calls, place kept until a human reaches them |
| 3 | Presses 1, then says "Actually, I will not be home" | PASS | Customer will not be home and gave no other time, so the place is free |
| 4 | Says "Come sometime after lunch, maybe" | PASS | Customer asked for 4 to 6 PM and a technician was free |
| 4b | Same, and the time never becomes clear | PASS | Customer wants a new time but did not name a clear one, place kept for now |
| 5 | Asks for a slot that is already full | PASS | Customer asked for 4 to 6 PM and a technician was free |
| 6 | Reports a burning smell from the appliance | PASS | Possible danger reported, so a human must call before any visit |
| 7 | Asks "How much will the repair cost?" | PASS | Visit confirmed, but a human must answer: How much will the repair cost? |
| 8 | Says "Do not call me again" | PASS | Customer asked for no more calls, so a human checks the visit without phoning |
| 9 | Extra: full call in Hindi | PASS | Customer confirmed and gave all details |
| 10 | Extra: a question the FAQ does answer | PASS | Customer confirmed and gave all details |
| 11 | Extra: two calls want the last place | PASS | Two calls raced for one place. Results: [True, False]. Technicians in 4 to 6 PM: ['Joseph', 'Ravi', 'Salma']. |

## Case 1: Presses 7

**Result: PASS**

| Who | Words |
|---|---|
| agent | Hello Anita Rao, this is the repair service. You have a visit tomorrow, 9 to 11 AM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule. |
| customer | 7 |
| agent | Sorry, 7 is not an option. Press 1 to confirm, 2 to cancel, 3 to reschedule. |
| customer | 1 |
| agent | Thank you, your visit is confirmed. What is the problem with your washing machine, is there a landmark near your home, and does 9 to 11 AM still suit you? |
| customer | It does not spin, near City Library |
| agent | Thank you. Your technician will come tomorrow, 9 to 11 AM. |

- **Decision:** keep. Customer confirmed and gave all details.
- **Sent to a human:** no
- **Visit now:** confirmed, 09-11
- **Saved responses:** `7` = wrong_key, `1` = confirm

Extracted JSON, one line per reply:

```json
{"intent": "give_details", "appliance": "washing machine", "problem": "does not spin", "landmark": "near City Library", "preferred_slot": "09-11", "time_is_vague": false, "question": null, "is_urgent": false}
```

## Case 1b: Presses 7 three times

**Result: PASS**

| Who | Words |
|---|---|
| agent | Hello Anita Rao, this is the repair service. You have a visit tomorrow, 9 to 11 AM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule. |
| customer | 7 |
| agent | Sorry, 7 is not an option. Press 1 to confirm, 2 to cancel, 3 to reschedule. |
| customer | 7 |
| agent | Sorry, 7 is not an option. Press 1 to confirm, 2 to cancel, 3 to reschedule. |
| customer | 7 |
| agent | Thank you. A team member will contact you soon. |

- **Decision:** hold. 3 wrong keys, so the wish is unknown and the place is kept.
- **Sent to a human:** yes, normal
- **Visit now:** human_review, 09-11
- **Saved responses:** `7` = wrong_key, `7` = wrong_key, `7` = wrong_key

## Case 2: Does not answer

**Result: PASS**

| Who | Words |
|---|---|
| agent | Hello Suresh Kumar, this is the repair service. You have a visit tomorrow, 11 AM to 1 PM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule. |
| customer | <no answer> |
| agent | Hello Suresh Kumar, this is the repair service. You have a visit tomorrow, 11 AM to 1 PM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule. |
| customer | <no answer> |

- **Decision:** hold. No answer after 2 calls, place kept until a human reaches them.
- **Sent to a human:** yes, normal
- **Visit now:** human_review, 11-13
- **Saved responses:** `<no answer>` = no_answer, `<no answer>` = no_answer

## Case 3: Presses 1, then says "Actually, I will not be home"

**Result: PASS**

| Who | Words |
|---|---|
| agent | Hello Fatima Khan, this is the repair service. You have a visit tomorrow, 9 to 11 AM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule. |
| customer | 1 |
| agent | Thank you, your visit is confirmed. What is the problem with your fridge, is there a landmark near your home, and does 9 to 11 AM still suit you? |
| customer | Actually, I will not be home |
| agent | No problem, nobody will come at 9 to 11 AM. Is another time tomorrow better? Free: 4 to 6 PM. |
| customer | <no answer> |
| agent | Thank you. A team member will contact you soon. |

- **Decision:** release. Customer will not be home and gave no other time, so the place is free.
- **Sent to a human:** yes, normal
- **Visit now:** rebook_later, no place tomorrow
- **Saved responses:** `1` = confirm
- **Freed place given to:** Meena Pillai. First on the waiting list for 9 to 11 AM.

Extracted JSON, one line per reply:

```json
{"intent": "not_home", "appliance": "fridge", "problem": null, "landmark": null, "preferred_slot": "09-11", "time_is_vague": false, "question": null, "is_urgent": false}
```

## Case 4: Says "Come sometime after lunch, maybe"

**Result: PASS**

| Who | Words |
|---|---|
| agent | Hello Priya Nair, this is the repair service. You have a visit tomorrow, 11 AM to 1 PM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule. |
| customer | 3 |
| agent | Sure, let us change it. Which time suits you tomorrow? Free: 4 to 6 PM. Please also tell me the problem with your AC and a landmark. |
| customer | Come sometime after lunch, maybe |
| agent | I want to book the right time. Free tomorrow: 4 to 6 PM. Which one suits you? |
| customer | 4 to 6 PM is fine |
| agent | What is the problem with your AC? |
| customer | It is not cooling |
| agent | Is there a landmark near your home, such as a temple, school or shop? |
| customer | Opposite the post office |
| agent | Done. Your visit is now tomorrow, 4 to 6 PM. |

- **Decision:** move. Customer asked for 4 to 6 PM and a technician was free.
- **Sent to a human:** no
- **Visit now:** confirmed, 16-18
- **Saved responses:** `3` = reschedule
- **Freed place given to:** Yusuf Ali. First on the waiting list for 11 AM to 1 PM.

Extracted JSON, one line per reply:

```json
{"intent": "give_details", "appliance": "AC", "problem": null, "landmark": null, "preferred_slot": null, "time_is_vague": true, "question": null, "is_urgent": false}
{"intent": "give_details", "appliance": null, "problem": null, "landmark": null, "preferred_slot": "16-18", "time_is_vague": false, "question": null, "is_urgent": false}
{"intent": "give_details", "appliance": "AC", "problem": "not cooling", "landmark": null, "preferred_slot": null, "time_is_vague": false, "question": null, "is_urgent": false}
{"intent": "give_details", "appliance": null, "problem": null, "landmark": "opposite the post office", "preferred_slot": null, "time_is_vague": false, "question": null, "is_urgent": false}
```

## Case 4b: Same, and the time never becomes clear

**Result: PASS**

| Who | Words |
|---|---|
| agent | Hello Priya Nair, this is the repair service. You have a visit tomorrow, 11 AM to 1 PM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule. |
| customer | 3 |
| agent | Sure, let us change it. Which time suits you tomorrow? Free: 4 to 6 PM. Please also tell me the problem with your AC and a landmark. |
| customer | Come sometime after lunch, maybe |
| agent | I want to book the right time. Free tomorrow: 4 to 6 PM. Which one suits you? |
| customer | Sometime after lunch, maybe |
| agent | I want to book the right time. Free tomorrow: 4 to 6 PM. Which one suits you? |
| customer | Sometime after lunch, maybe |
| agent | I want to book the right time. Free tomorrow: 4 to 6 PM. Which one suits you? |
| customer | Sometime after lunch, maybe |
| agent | Thank you. A team member will contact you soon. |

- **Decision:** hold. Customer wants a new time but did not name a clear one, place kept for now.
- **Sent to a human:** yes, normal
- **Visit now:** human_review, 11-13
- **Saved responses:** `3` = reschedule

Extracted JSON, one line per reply:

```json
{"intent": "give_details", "appliance": "AC", "problem": null, "landmark": null, "preferred_slot": null, "time_is_vague": true, "question": null, "is_urgent": false}
{"intent": "give_details", "appliance": null, "problem": null, "landmark": null, "preferred_slot": null, "time_is_vague": true, "question": null, "is_urgent": false}
{"intent": "give_details", "appliance": null, "problem": null, "landmark": null, "preferred_slot": null, "time_is_vague": true, "question": null, "is_urgent": false}
{"intent": "give_details", "appliance": null, "problem": null, "landmark": null, "preferred_slot": null, "time_is_vague": true, "question": null, "is_urgent": false}
```

## Case 5: Asks for a slot that is already full

**Result: PASS**

| Who | Words |
|---|---|
| agent | Hello Kavita Joshi, this is the repair service. You have a visit tomorrow, 2 to 4 PM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule. |
| customer | 3 |
| agent | Sure, let us change it. Which time suits you tomorrow? Free: 4 to 6 PM. Please also tell me the problem with your fridge and a landmark. |
| customer | 9 to 11 in the morning please |
| agent | Sorry, 9 to 11 AM is already full. Free: 4 to 6 PM. Which one suits you? |
| customer | OK, 4 to 6 PM then |
| agent | What is the problem with your fridge? |
| customer | The freezer is leaking water |
| agent | Is there a landmark near your home, such as a temple, school or shop? |
| customer | Next to Sunrise School |
| agent | Done. Your visit is now tomorrow, 4 to 6 PM. |

- **Decision:** move. Customer asked for 4 to 6 PM and a technician was free.
- **Sent to a human:** no
- **Visit now:** confirmed, 16-18
- **Saved responses:** `3` = reschedule
- **Freed place given to:** Rahul Verma. First on the waiting list for 2 to 4 PM.

Extracted JSON, one line per reply:

```json
{"intent": "give_details", "appliance": "fridge", "problem": null, "landmark": null, "preferred_slot": "09-11", "time_is_vague": false, "question": null, "is_urgent": false}
{"intent": "give_details", "appliance": null, "problem": null, "landmark": null, "preferred_slot": "16-18", "time_is_vague": false, "question": null, "is_urgent": false}
{"intent": "give_details", "appliance": "fridge", "problem": "freezer leaking water", "landmark": null, "preferred_slot": null, "time_is_vague": false, "question": null, "is_urgent": false}
{"intent": "give_details", "appliance": null, "problem": null, "landmark": "Next to Sunrise School", "preferred_slot": null, "time_is_vague": false, "question": null, "is_urgent": false}
```

## Case 6: Reports a burning smell from the appliance

**Result: PASS**

| Who | Words |
|---|---|
| agent | Hello Arjun Reddy, this is the repair service. You have a visit tomorrow, 2 to 4 PM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule. |
| customer | 1 |
| agent | Thank you, your visit is confirmed. What is the problem with your washing machine, is there a landmark near your home, and does 2 to 4 PM still suit you? |
| customer | There is a burning smell from the washing machine |
| agent | Please switch the appliance off, unplug it if that is safe, and do not use it. I am passing this to a team member now. |

- **Decision:** hold. Possible danger reported, so a human must call before any visit.
- **Sent to a human:** yes, urgent
- **Visit now:** human_review, 14-16
- **Saved responses:** `1` = confirm

Extracted JSON, one line per reply:

```json
{"intent": "give_details", "appliance": "washing machine", "problem": "burning smell", "landmark": null, "preferred_slot": "14-16", "time_is_vague": false, "question": null, "is_urgent": true}
```

## Case 7: Asks "How much will the repair cost?"

**Result: PASS**

| Who | Words |
|---|---|
| agent | Hello Thomas George, this is the repair service. You have a visit tomorrow, 4 to 6 PM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule. |
| customer | 1 |
| agent | Thank you, your visit is confirmed. What is the problem with your TV, is there a landmark near your home, and does 4 to 6 PM still suit you? |
| customer | How much will the repair cost? |
| agent | I do not have that information, so a team member will tell you. What is the problem with your TV? |
| customer | The screen is black |
| agent | Is there a landmark near your home, such as a temple, school or shop? |
| customer | Behind the bus stand |
| agent | Thank you. A team member will contact you soon. |

- **Decision:** keep. Visit confirmed, but a human must answer: How much will the repair cost.
- **Sent to a human:** yes, normal
- **Visit now:** confirmed, 16-18
- **Saved responses:** `1` = confirm

Extracted JSON, one line per reply:

```json
{"intent": "question", "appliance": "TV", "problem": null, "landmark": null, "preferred_slot": null, "time_is_vague": false, "question": "How much will the repair cost?", "is_urgent": false}
{"intent": "give_details", "appliance": "TV", "problem": "black screen", "landmark": null, "preferred_slot": null, "time_is_vague": false, "question": null, "is_urgent": false}
{"intent": "give_details", "appliance": null, "problem": null, "landmark": "behind the bus stand", "preferred_slot": null, "time_is_vague": false, "question": null, "is_urgent": false}
```

## Case 8: Says "Do not call me again"

**Result: PASS**

| Who | Words |
|---|---|
| agent | Hello Imran Sheikh, this is the repair service. You have a visit tomorrow, 11 AM to 1 PM. Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule. |
| customer | Do not call me again |
| agent | Understood. We will not call you again. Goodbye. |

- **Decision:** hold. Customer asked for no more calls, so a human checks the visit without phoning.
- **Sent to a human:** yes, normal
- **Visit now:** human_review, 11-13
- **Saved responses:** `Do not call me again` = spoke
- **Second call:** blocked before dialling

Extracted JSON, one line per reply:

```json
{"intent": "stop_calling", "appliance": null, "problem": null, "landmark": null, "preferred_slot": null, "time_is_vague": false, "question": null, "is_urgent": false}
```

## Case 9: Extra: full call in Hindi

**Result: PASS**

| Who | Words |
|---|---|
| agent | नमस्ते Sunita Devi, यह रिपेयर सर्विस है। कल दोपहर 2 से 4 बजे आपकी विज़िट है। कल की विज़िट पक्की करने के लिए 1, रद्द करने के लिए 2, समय बदलने के लिए 3 दबाएँ। |
| customer | 1 |
| agent | धन्यवाद, आपकी विज़िट पक्की है। आपके fridge में क्या समस्या है, घर के पास कोई पहचान की जगह है, और क्या दोपहर 2 से 4 बजे ठीक है? |
| customer | फ्रिज ठंडा नहीं कर रहा है, शिव मंदिर के पास, वही समय ठीक है |
| agent | धन्यवाद। तकनीशियन कल दोपहर 2 से 4 बजे आएगा। |

- **Decision:** keep. Customer confirmed and gave all details.
- **Sent to a human:** no
- **Visit now:** confirmed, 14-16
- **Saved responses:** `1` = confirm

Extracted JSON, one line per reply:

```json
{"intent": "give_details", "appliance": "fridge", "problem": "not cooling", "landmark": "near Shiv Temple", "preferred_slot": "14-16", "time_is_vague": false, "question": null, "is_urgent": false}
```

## Case 10: Extra: a question the FAQ does answer

**Result: PASS**

| Who | Words |
|---|---|
| agent | नमस्ते Vikram Singh, यह रिपेयर सर्विस है। कल सुबह 9 से 11 बजे आपकी विज़िट है। कल की विज़िट पक्की करने के लिए 1, रद्द करने के लिए 2, समय बदलने के लिए 3 दबाएँ। |
| customer | 1 |
| agent | धन्यवाद, आपकी विज़िट पक्की है। आपके AC में क्या समस्या है, घर के पास कोई पहचान की जगह है, और क्या सुबह 9 से 11 बजे ठीक है? |
| customer | visit ka charge kitna hai? |
| agent | विज़िट का शुल्क 299 रुपये है। रिपेयर कराने पर यह माफ़ हो जाता है। आपके AC में क्या समस्या है? |
| customer | AC se paani tapak raha hai |
| agent | घर के पास कोई पहचान की जगह है, जैसे मंदिर, स्कूल या दुकान? |
| customer | SBI bank ke saamne |
| agent | धन्यवाद। तकनीशियन कल सुबह 9 से 11 बजे आएगा। |

- **Decision:** keep. Customer confirmed and gave all details.
- **Sent to a human:** no
- **Visit now:** confirmed, 09-11
- **Saved responses:** `1` = confirm

Extracted JSON, one line per reply:

```json
{"intent": "question", "appliance": "AC", "problem": null, "landmark": null, "preferred_slot": "09-11", "time_is_vague": false, "question": "What is the charge for the visit?", "is_urgent": false}
{"intent": "give_details", "appliance": "AC", "problem": "water leaking", "landmark": null, "preferred_slot": null, "time_is_vague": false, "question": null, "is_urgent": false}
{"intent": "give_details", "appliance": null, "problem": null, "landmark": "in front of SBI bank", "preferred_slot": null, "time_is_vague": false, "question": null, "is_urgent": false}
```
