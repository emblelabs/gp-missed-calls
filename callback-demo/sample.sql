-- One fictional queue, replayed three ways. Times are minutes from the start.
CREATE TABLE requests (
    request_id TEXT PRIMARY KEY NOT NULL,
    requested_minute INTEGER NOT NULL
);
CREATE TABLE attempts (
    scenario TEXT NOT NULL,
    attempt_id TEXT NOT NULL,
    request_id TEXT NOT NULL REFERENCES requests(request_id),
    attempted_minute INTEGER NOT NULL,
    acknowledged_minute INTEGER CHECK (acknowledged_minute >= attempted_minute),
    PRIMARY KEY (scenario, attempt_id)
);

INSERT INTO requests VALUES ('REQ-A', 0), ('REQ-B', 1), ('REQ-C', 2);

-- Each run has the same three dialing slots by minute 15.
INSERT INTO attempts VALUES
    ('retry', 'TRY-1', 'REQ-A',  4, NULL),
    ('retry', 'TRY-2', 'REQ-A',  8, NULL),
    ('retry', 'TRY-3', 'REQ-B', 12, NULL),
    ('retry', 'TRY-4', 'REQ-C', 16, 17),

    ('no_reply', 'TRY-1', 'REQ-A',  4, NULL),
    ('no_reply', 'TRY-2', 'REQ-B',  8, NULL),
    ('no_reply', 'TRY-3', 'REQ-C', 12, NULL),

    ('acknowledged', 'TRY-1', 'REQ-A',  4,  5),
    ('acknowledged', 'TRY-2', 'REQ-B',  8,  9),
    ('acknowledged', 'TRY-3', 'REQ-C', 12, 13);
