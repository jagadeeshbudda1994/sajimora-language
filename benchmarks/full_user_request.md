<USER_REQUEST>
This is the first result that makes me genuinely optimistic about Sajimora Intelligent AI.

The 3B model is no longer my preferred production candidate. I would move the 1.5B model into the lead, while keeping 0.5B as a serious alternative.

However, I would not start fine-tuning yet.

### 1\. What the results tell us

![Qwen IA - Suite de modelos de lenguaje de Alibaba Cloud](https://images.openai.com/static-rsc-4/TO2HMKeiH0mY43G2JpujkqXPUKw7j3C4HwwRNPfOMavtU8tQNdvzS3FemKFywarhwDhQCxNHwHZ7RJWaN_HdXelCWgkBHw1wPIrufCzo83M4shddz9DRXKIwe3LrS7_WWal--busIcjHDMApfulRkrpZ3JgVBSBw-HBhVfbbnV6McKX7ybQcI29-dqpiMqvL?purpose=fullsize)

Qwen2.5-Coder-0.5B

Efficiency winner

### 574 MB

Peak RSS · 2.82 seconds p50

![Qwen IA - Suite de modelos de lenguaje de Alibaba Cloud](https://images.openai.com/static-rsc-4/TO2HMKeiH0mY43G2JpujkqXPUKw7j3C4HwwRNPfOMavtU8tQNdvzS3FemKFywarhwDhQCxNHwHZ7RJWaN_HdXelCWgkBHw1wPIrufCzo83M4shddz9DRXKIwe3LrS7_WWal--busIcjHDMApfulRkrpZ3JgVBSBw-HBhVfbbnV6McKX7ybQcI29-dqpiMqvL?purpose=fullsize)

Qwen2.5-Coder-1.5B

My preferred candidate

### 1.71 GB

Peak RSS · 3.58 seconds p50

![Qwen IA - Suite de modelos de lenguaje de Alibaba Cloud](https://images.openai.com/static-rsc-4/TO2HMKeiH0mY43G2JpujkqXPUKw7j3C4HwwRNPfOMavtU8tQNdvzS3FemKFywarhwDhQCxNHwHZ7RJWaN_HdXelCWgkBHw1wPIrufCzo83M4shddz9DRXKIwe3LrS7_WWal--busIcjHDMApfulRkrpZ3JgVBSBw-HBhVfbbnV6McKX7ybQcI29-dqpiMqvL?purpose=fullsize)

Sajimora 3B

Do not prioritize

### 3.28 GB

Peak RSS · 14.26 seconds p50

The 1.5B model offers a reasonable balance between memory consumption and potential reasoning capability.

The 0.5B model is particularly interesting for constrained JSON generation and straightforward intent classification.

### 2\. My proposed model strategy

| Sajimora capability           | Preferred candidate                  |
| ----------------------------- | ------------------------------------ |
| Natural-language intent       | 0.5B / 1.5B                          |
| JSON task generation          | 0.5B                                 |
| Sajimora language assistance  | 1.5B                                 |
| Dynamic URL interpretation    | 1.5B                                 |
| Cross-repository intelligence | 1.5B                                 |
| Ambiguity detection           | Whichever passes stronger validation |

These are experimental assignments, not established performance conclusions.

I would initially keep one shared model instance and switch task profiles rather than load multiple models simultaneously.

### 3\. Don't fine-tune yet

There is something important missing from this comparison.

We need to establish whether the 1.5B model can perform all three jobs:

* Understand ordinary human language.

* Generate correct structured instructions for Salsa and Red Rowan.

* Interpret dynamic repository evidence without inventing conclusions.

The current comparison does not establish this.

Also, 0% FCR is encouraging, but the five ambiguous cases per model are far too few to certify safety.

And the claimed four-minute fine-tuning time needs independent verification. Training duration alone says nothing about resulting quality.

### 4\. My next experiment: Phase 2.3

I recommend a 150-case evaluation.

| Category                           | Cases |
| ---------------------------------- | ----- |
| Natural-language intent            | 40    |
| Sajimora language understanding    | 35    |
| Salsa/Red Rowan JSON orchestration | 25    |
| Dynamic URL interpretation         | 30    |
| Ambiguous and adversarial cases    | 20    |
| Total                              | 150   |

Compare both 0.5B and 1.5B using identical test inputs.

Measure:

* Intent accuracy.

* JSON schema validity.

* Correct Salsa/Red Rowan task selection.

* Parser acceptance of generated Sajimora code specifications.

* Exact candidate recall.

* Unsupported candidate rate.

* Correct abstention.

* Peak RSS and latency.

Keep this evaluation separate from the existing sealed 275-case holdout.

### 5\. One additional architectural improvement

I want Sajimora Intelligent AI to use a compact intermediate representation.

For example:

User:

"Create a sensor management application with authentication and telemetry."

AI output:

```json
{
  "intent": "build_application",
  "domain": "sensor_management",
  "requirements": [
    "authentication",
    "sensor_crud",
    "telemetry"
  ],
  "language": "sajimora",
  "execution": {
    "orchestrator": "salsa",
    "source_engine": "red_rowan",
    "tests_required": true
  }
}
```

This is an illustrative contract; actual field names must follow the real Salsa and Red Rowan interfaces.

The benefit is that the model doesn't need to generate the entire application. It needs to understand what the user wants and produce an accurate execution specification.

### 6\. My final decision

Recommended direction

* Keep 3B as the historical baseline.

* Promote 1.5B as the leading candidate.

* Retain 0.5B for comparison.

* Complete Phase 2.3.

* Fine-tune only after identifying capability-specific weaknesses.

* Keep production integration blocked until independent validation passes.

One thing I want us to remember:

Sajimora Intelligent AI is not just a dynamic URL resolver. It is intended to be the intelligence layer connecting natural-language users, the Sajimora language, Salsa, Red Rowan and repository intelligence.

We should select the model that performs that entire orchestration reliably, not simply the model that wins a URL benchmark.

</USER_REQUEST>
<ADDITIONAL_METADATA>
The current local time is: 2026-11-02T11:19:55+05:30.
</ADDITIONAL_METADATA>