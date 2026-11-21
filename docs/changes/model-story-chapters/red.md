## T1: Write the fixture, the Story tests and the stubs (red)  2026-11-20
$ pnpm exec vitest run src/lib/model/chapterGraph.test.ts src/lib/model/chapterLayout.test.ts src/lib/model/storySteps.test.ts src/lib/model/roundedPath.test.ts
31 x Error: not implemented (S1.1-S6.4, R1-R3)
Tests  31 failed (31)
was-sha256: 1dffa7e99c633baacb8cb904ae847355fee2f2743225f6e034ae497088c6667d  web/src/test/modelFixture.ts
was-sha256: 8692c1ae8a5e0a1cccdda26ed16dfa5650347433bfc63fce7f7a1fbe034153b7  web/src/lib/model/chapterGraph.test.ts
was-sha256: 3d5d310a6569ff3d22348dcf477f26aa8ebd835f48fe801e527661e42a29e432  web/src/lib/model/chapterLayout.test.ts
was-sha256: a460ab96699511f5048124c0382931de9fcc98718ad08b0cdb73412523972654  web/src/lib/model/storySteps.test.ts
was-sha256: 70274f2c8bd473a03d739a27d8cec0d67f1397e1842973ec8a541b4695951611  web/src/lib/model/roundedPath.test.ts

## Revision: inputs as card chips, bezier edges, one exit chip (user-approved)  2026-11-20
changed: tests updated with the user's ok after the visual check (chapter view too confusing): S1.1, S1.3, S2.1-S2.4, new S2.5, S3.3 (no routes), S4.1, S6.1-S6.3 (height 116); R1-R3 deleted with roundedPath.ts
$ pnpm exec vitest run src/lib/model  (before implementation)
11 failed on assertions: S1.1, S1.3, S2.1, S2.2, S2.3, S2.4, S2.5, S4.1, S6.1, S6.2, S6.3
sha256: 1dffa7e99c633baacb8cb904ae847355fee2f2743225f6e034ae497088c6667d  web/src/test/modelFixture.ts
sha256: 0555c05d259d234d3180e8ea1ce821350746dc9f48bc551513c92419a74980ec  web/src/lib/model/chapterGraph.test.ts
was-sha256: 17027c29135d3e6545534e4a63fec7cbfd8e636840168d60928bb845c2b62e78  web/src/lib/model/chapterLayout.test.ts
was-sha256: f9c99266b577f31bc53f9792bfa79963805dbf8c65ce3a013a65f37e880c9461  web/src/lib/model/storySteps.test.ts

## Notebook T1: notebook tests and stubs (red)  2026-11-20
$ pnpm exec vitest run src/lib/model/storySteps.test.ts src/lib/model/notebook.test.ts
8 x Error: not implemented (O1-O3, N1-N5); S4.2-S4.6 pass
sha256: 90f2f8f9ceb2fdc6d5df1256126cea7a5cfab303254f66ab2929fb0e2d1d3455  web/src/lib/model/storySteps.test.ts
sha256: b095ef284e439d8c0567b9a4a9200e285e7cbd755d90aab6d42f6cc6e1ee16d9  web/src/lib/model/notebook.test.ts
