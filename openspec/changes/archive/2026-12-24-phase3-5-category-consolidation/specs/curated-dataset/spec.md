# Spec Delta

## MODIFIED Requirements

### Requirement: Controlled taxonomy
Each talk SHALL have exactly one `category`, drawn from this list, in this order:
1. Python Language & Idioms
2. Advanced Python
3. Software Design & Architecture
4. Testing & Code Quality
5. Data Science & Databases
6. Packaging & Deployment
7. Python in Production

Category values in the YAML SHALL be plain text with no emojis. A category with no talks SHALL NOT be used. The report SHALL show the count for each category.

#### Scenario: Topic beats format
- **WHEN** a keynote is mainly about one technical topic
- **THEN** it is placed in that topic's category with a `keynote` tag. There is no format category.

#### Scenario: Category outside the list rejected
- **WHEN** validation finds a category not in the allowed list, such as `Keynotes`
- **THEN** validation fails and names the offending entry

### Requirement: Tag conventions
Tags SHALL be lowercase kebab-case strings, unique within an entry. They SHALL describe the topic rather than repeat the category. Presentation formats SHALL be expressed only as tags, for example `keynote`, `tutorial`, `workshop`, `webinar`, `lightning-talk` and `meetup`, never as a category or a separate field.

#### Scenario: Well-formed tags
- **WHEN** a talk on class decorators is tagged
- **THEN** its tags look like `decorators`, `metaprogramming`, not `Decorators` or `advanced-python`

#### Scenario: Format as a tag
- **WHEN** a talk is a tutorial session
- **THEN** it carries a `tutorial` tag and its category reflects its subject

## ADDED Requirements

### Requirement: Classification principles
Categories SHALL represent technical subject matter. Each talk SHALL have one primary category, chosen by its primary subject, and SHALL NOT be duplicated across categories. Multiple descriptive tags are allowed.

#### Scenario: No duplicate classification
- **WHEN** a talk fits two subjects
- **THEN** it appears once, under its primary subject, with tags for the secondary subject

### Requirement: Taxonomy growth
Generic catch-all categories SHALL NOT be created. A new category SHALL be introduced only when the collection's content justifies it, and SHALL NOT be left empty.

#### Scenario: Catch-all rejected
- **WHEN** a contributor proposes a category such as "Miscellaneous" or "Engineering Practices" for talks that fit existing subjects
- **THEN** the talks are classified under their subjects instead and no category is added

### Requirement: Titles preserved on reclassification
An official talk title SHALL NOT be changed because of classification, for example by removing "Keynote" from it.

#### Scenario: Keynote title preserved
- **WHEN** a talk titled "Keynote: Kubernetes for Pythonistas" is classified under Packaging & Deployment
- **THEN** its title still begins with "Keynote:" and it keeps its `keynote` tag
