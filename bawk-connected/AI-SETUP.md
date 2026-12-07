# Connect OpenAI to Bawk

1. Open `website/.env` in a text editor on the server Mac.
2. Put your key after the equals sign on this line: `OPENAI_API_KEY=your-key-here`.
3. Leave `BAWK_AI_MODEL=gpt-4.1-mini`, or set another Responses API model supporting Structured Outputs.
4. Start the current repository's `website/Start-Bawk.command`. If Bawk was already running before installing this update, stop and restart it. Changes to the key file are read on the next AI action.
5. Sign in, select a client and goal, and expand **Options** beside **Generate with AI** and choose **Check AI setup**. This checks that a key is configured; generating a draft tests the provider connection.

The key file is private to this Mac, excluded from Git, and never served to browsers or iOS. You can alternatively set `OPENAI_API_KEY` and `BAWK_AI_MODEL` as server environment variables; these take precedence over the file. No extra Python package is needed. Do not put the key in browser JavaScript or the iOS app.

## Generate problem sets

At the bottom left of the problem-set editor, choose **Generate with AI**. Context is built automatically from the saved client profile, the current problem-set title, and the selected goal title, description, and mastery criteria. There is no manual learning-context field. Under **Options**, choose a format: **Mixed** (the default), **Multiple choice**, or **Open-ended**, and a question count. Mixed requires 2–10 questions and alternates formats; single-format sets allow 1–10 questions. Generation appends to the current draft, keeping existing questions; the maximum set size remains 30. A supplied set title is retained.

The API receives the client's age in years when a birthday is available, preferred spoken language (English when blank), and optional self-described ethnicity. It uses ethnicity only for respectful cultural context and must not infer traditions, interests, ability, or behavior. Names, exact birthdays, addresses, caregivers, and session notes are not sent. All learner-facing text follows the preferred language. Save profile changes before generating.

Review/edit scenarios, choices, answer keys, open-ended examples and rubrics, explanations, and hints. Save a draft or assign using the existing buttons. Generated content is never automatically assigned. Structured output and local validation catch malformed questions but cannot guarantee educational correctness.

## Feedback and review

Each question has **AI feedback tools**. **Suggest explanation & hint** shows editable suggestions; **Apply feedback to question** copies them into the draft. Save/assign to keep the changes. Multiple-choice correctness continues to use the approved answer key. Approved explanations and hints are used by the existing practice feedback flow; the app still highlights the correct choice after an incorrect attempt.

For an open-ended question, enter a sample learner answer and choose **Preview response feedback**. The preview uses that question's rubric and is not saved as a learner response.

Open-ended evaluation is already implemented as rubric-based AI review: **meets criteria**, **not yet**, or **uncertain**. Equivalent wording is accepted when permitted by the rubric; ambiguous evidence is flagged for supervisor review.

During client practice, open-ended answers are automatically evaluated against the saved question and acceptance criteria. A correct first attempt is **Independent**. After an unsuccessful answer, the client receives feedback and may try again; a correct retry is **Prompted**. Three unsuccessful answers end the question as **No response**. Correct answers on the third attempt remain Prompted. Provider failures do not consume an attempt or mark an answer incorrect. Server-side records preserve each attempt and its AI feedback; duplicate requests do not add attempts.

The supervisor can inspect the response and AI feedback history and manually set the trial result to **Independent**, **Prompted**, or **No response**. Corrections update the practice statistics while retaining the original AI history. The existing supervisor feedback drafting/review tools remain available.

Each client answer evaluation and explicit supervisor AI action uses API credits. Saving a manual result or edited review does not call AI. Missing keys, rejected credentials, rate/credit limits, refusals, timeouts, and incomplete drafts leave existing work unchanged. Requests use `store=false`, a fixed OpenAI endpoint, a 60-second timeout, bounded output, and at most two concurrent provider requests. No automatic paid retries occur.

## Validation

Run `python3 -m unittest discover -s tests -p 'test_*.py' -v`. AI tests mock the provider, so they do not require a key or spend credits. A live provider test must be performed after configuring your key.


## Optional video scenarios (Runway)

As of October 19, 2026, OpenAI's Videos API and Sora 2 were retired on September 24, 2026, with no named replacement in the [official deprecations](https://developers.openai.com/api/docs/deprecations). Bawk therefore uses a separate optional Runway integration for generated visual scenarios.

Add `RUNWAYML_API_SECRET=your_runway_dev_key` to `website/.env` on the server Mac and restart. Runway Dev access and credits are separate from OpenAI. In a problem editor, enter a fictional scene and an accessible description in the client's preferred language, explicitly start the paid render, and check its status. Bawk requests one five-second landscape Gen-4.5 clip. The supervisor must watch it and verify the description, question, and answer key before saving the set. A video does not change the answer format: questions can still be multiple choice or open ended. Clips are visual scenarios; Bawk does not promise generated narration or spoken-language audio. The localized written description remains available if video cannot play.

The server stores rendered MP4s under `website/data/videos/` because provider output links expire. Back up this directory alongside the database. Playback requires supervisor ownership or an active assignment on a paired client. Provider keys and signed output URLs are never sent to clients. Start requests retain a stable request ID to prevent accidental duplicate charges; a lost start response must be checked in the Runway account before creating a fresh request. No automatic generation retries are performed.

In the editor, use **Refresh video status** at least five seconds apart; it does not start another render. Preview the finished clip, edit its description, choose **Approve video and description & attach**, then save or assign. **Remove attached video** clears it from the draft; save to keep that change. Run `node tests/test_video_ui.js` for editor checks.

Provider references: [Runway text-to-video guide](https://docs.dev.runwayml.com/guides/using-the-api/) and [output storage requirements](https://docs.dev.runwayml.com/assets/outputs/). Live rendering requires a configured account and was not performed during offline tests.
