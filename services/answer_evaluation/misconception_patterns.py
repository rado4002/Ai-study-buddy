"""Rule patterns for first-pass CS misconception detection."""

from dataclasses import dataclass


@dataclass(frozen=True)
class MisconceptionPattern:
    """A lightweight phrase-based misconception rule."""

    topic: str
    name: str
    phrases: tuple[str, ...]
    reason: str


MISCONCEPTION_PATTERNS = [
    MisconceptionPattern(
        topic="Stack",
        name="stack_confused_with_fifo",
        phrases=(
            "oldest item first",
            "first item added",
            "first in first out",
            "fifo",
            "removes the first item",
        ),
        reason="Confuses stack LIFO behavior with FIFO order.",
    ),
    MisconceptionPattern(
        topic="Stack",
        name="push_confused_with_pop",
        phrases=("push removes", "push removes the top item"),
        reason="Confuses push with pop removal.",
    ),
    MisconceptionPattern(
        topic="Queue",
        name="queue_confused_with_lifo",
        phrases=("newest item first", "last item first", "last in first out", "lifo"),
        reason="Confuses queue FIFO behavior with LIFO order.",
    ),
    MisconceptionPattern(
        topic="Queue",
        name="dequeue_confused_with_enqueue",
        phrases=("dequeue adds", "dequeue adds a new item", "dequeue adds to the back"),
        reason="Confuses dequeue removal with enqueue insertion.",
    ),
    MisconceptionPattern(
        topic="Binary Search",
        name="binary_search_sorts_first",
        phrases=("sorts the list first", "sorts before", "sort the list before", "does the sorting"),
        reason="Confuses binary search with sorting before search.",
    ),
    MisconceptionPattern(
        topic="Binary Search",
        name="binary_search_works_unsorted",
        phrases=("does not need sorted", "works on unsorted", "any list", "unsorted list"),
        reason="Misses the sorted input requirement for binary search.",
    ),
    MisconceptionPattern(
        topic="Binary Search",
        name="binary_search_starts_first_element",
        phrases=("first element first", "starts with the first element"),
        reason="Confuses binary search with linear search.",
    ),
    MisconceptionPattern(
        topic="Primary Key",
        name="primary_key_confused_with_foreign_key",
        phrases=("foreign key", "references another table", "links to another table", "connects tables"),
        reason="Confuses a primary key with a foreign key relationship.",
    ),
    MisconceptionPattern(
        topic="Primary Key",
        name="primary_key_not_unique",
        phrases=("can be duplicated", "duplicate primary", "same for every row", "same primary key"),
        reason="Contradicts the uniqueness requirement for primary keys.",
    ),
    MisconceptionPattern(
        topic="Class/Object",
        name="class_confused_with_object",
        phrases=("object is the blueprint", "class is the created thing", "same thing as a class"),
        reason="Confuses class blueprint and object instance roles.",
    ),
    MisconceptionPattern(
        topic="Recursion",
        name="recursion_confused_with_loop",
        phrases=("just a loop", "same as a loop", "only a loop"),
        reason="Confuses recursion with ordinary looping.",
    ),
    MisconceptionPattern(
        topic="Recursion",
        name="recursion_stops_by_memory",
        phrases=("memory becomes full", "computer memory becomes full", "runs out of memory"),
        reason="Confuses a base case with a memory failure.",
    ),
    MisconceptionPattern(
        topic="Inheritance",
        name="inheritance_confused_with_object_creation",
        phrases=("copies all data", "creates objects", "object creation", "copy every object"),
        reason="Confuses inheritance with object creation or object copying.",
    ),
    MisconceptionPattern(
        topic="Function",
        name="function_confused_with_variable",
        phrases=("function is only a variable", "function is a variable"),
        reason="Confuses functions with variables.",
    ),
    MisconceptionPattern(
        topic="Function",
        name="parameter_confused_with_output",
        phrases=("parameters are outputs", "parameters are returned"),
        reason="Confuses parameters with returned outputs.",
    ),
    MisconceptionPattern(
        topic="Loop",
        name="loop_runs_once",
        phrases=("runs only one time", "runs one time"),
        reason="Contradicts loop repetition.",
    ),
    MisconceptionPattern(
        topic="Loop",
        name="stopping_condition_repeats_forever",
        phrases=("stopping condition makes the loop repeat forever", "condition makes the loop repeat forever"),
        reason="Reverses the purpose of a stopping condition.",
    ),
    MisconceptionPattern(
        topic="Array",
        name="array_single_value",
        phrases=("only store one value", "stores one value"),
        reason="Contradicts that arrays store multiple values.",
    ),
    MisconceptionPattern(
        topic="Array",
        name="index_confused_with_value",
        phrases=("indexes store the values", "index stores the value"),
        reason="Confuses an index with the stored element.",
    ),
    MisconceptionPattern(
        topic="Linked List",
        name="linked_list_confused_with_array",
        phrases=("side by side with indexes", "indexes like an array"),
        reason="Confuses linked list node links with array indexing.",
    ),
    MisconceptionPattern(
        topic="Linked List",
        name="linked_list_insertion_indexes",
        phrases=("indexes update automatically", "all indexes update"),
        reason="Explains linked-list insertion using array index behavior.",
    ),
    MisconceptionPattern(
        topic="Supervised Learning",
        name="supervised_without_labels",
        phrases=("without any labels", "no labels", "without labels"),
        reason="Confuses supervised learning with unlabeled learning.",
    ),
]
