// Find impacted workflows even when they have no test, and tests even when
// they have no run. The candidate of each run is part of the evidence.
MATCH (candidate:Candidate {compare: true})
OPTIONAL MATCH (candidate)-[:CHANGES]->(endpoint:Endpoint)
OPTIONAL MATCH (workflow:Workflow)-[:CALLS]->(endpoint)
OPTIONAL MATCH (test:TestCase)-[:COVERS]->(workflow)
OPTIONAL MATCH (run:TestRun)-[:EXECUTES]->(test)
OPTIONAL MATCH (run)-[:FOR_CANDIDATE]->(recorded:Candidate)
RETURN candidate.id AS candidate_id, candidate.title AS title,
       candidate.revision AS revision, candidate.sequence AS sequence,
       endpoint.id AS endpoint_id, endpoint.route AS route,
       workflow.id AS workflow_id, workflow.name AS workflow,
       test.id AS test_id, test.name AS test,
       run.id AS run_id, run.outcome AS outcome, run.attempt AS attempt,
       recorded.id AS run_candidate, recorded.sequence AS run_sequence
ORDER BY sequence, route, workflow_id, test_id, run_sequence DESC, attempt DESC, run_id
LIMIT 1000
