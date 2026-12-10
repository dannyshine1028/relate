# ReleaseTrace demo walkthrough

Target runtime **1:45**. Record the running app and a local terminal. The storefront and test records are fictional.

## Before recording

1. Run `python3 -B server.py` from the project directory and open `http://127.0.0.1:8091/`. Use a browser window wide enough to show the two candidates side by side.
2. Open a terminal in the same directory and prepare the read-only Cypher command below. Use the same `data/releases.rl` file as the dashboard.

## 0:00–0:16 · Show both candidates

**On screen.** Start on **Release evidence**. Click **Refresh from Relate** and wait for **2 candidates loaded from Relate**. Point to **1/2 verified** and **2/2 verified**.

**Say.** “Which candidate did this passing test run on? ReleaseTrace compares two candidates in this sample storefront. Both change the address validation API used by checkout and saved-address editing.”

## 0:16–0:43 · Find the gap in RC-17

**On screen.** Collapse **Checkout shipping step** on both sides so **Edit a saved address** is easy to see. On RC-17, trace the four fields from **Candidate** through **Covered by**. Point to **Needs evidence**, **No run recorded for this candidate**, and the RC-16 record.

**Say.** “Start with RC-seventeen. Follow the changed endpoint to the saved-address workflow and its test, E2E-two-oh-four. There is a passing result, but it belongs to RC-sixteen. RC-seventeen has no run for this test, so only one of its two affected workflows is verified.”

## 0:43–1:05 · Check the retry in RC-18

**On screen.** Move to the same workflow on RC-18. Point to **Attempt 1 · Failed**, then **Attempt 2 · Passed**, then **2/2 verified**.

**Say.** “RC-eighteen touches the same two workflows. The saved-address test failed on its first attempt and passed on its second. The dashboard keeps both attempts and uses the latest one on this candidate. With checkout also passing, both affected workflows are verified.”

![Live ReleaseTrace comparison with the saved-address workflow open for RC-17 and RC-18](demo-evidence-comparison.jpg)

## 1:05–1:32 · Show the persistent Relate store

**On screen.** Switch to the terminal and run this pre-staged command. Point to the RC-16 pass, the two RC-18 attempts, and the absence of an RC-17 row for this test.

```sh
relate query --database data/releases.rl --read-only --mode table \
  "MATCH (c:Candidate)<-[:FOR_CANDIDATE]-(r:TestRun)-[:EXECUTES]->(:TestCase {id: 'E2E-204'})
   RETURN c.id AS candidate, r.attempt AS attempt, r.outcome AS result
   ORDER BY candidate, attempt LIMIT 20"
```

**Say.** “This Cypher query opens the same persistent Relate file. It follows the test runs to their candidates. We can see one result for RC-sixteen and two for RC-eighteen. There is no RC-seventeen result for E2E-two-oh-four.”

## 1:32–1:45 · Close on the review decision

**On screen.** Return to the browser. Keep both candidate summaries visible.

**Say.** “RC-seventeen still needs a saved-address test run. RC-eighteen already has current passes for both workflows. That’s the difference ReleaseTrace gives the reviewer.”
