---
name: skill-authoring
description: Helps write good skills for Claude Code.
---

# Writing skills for Claude Code

Skills are one of the most useful features available today for working with
Claude Code, and a lot of people ask how to write them well. This document
collects the things that matter when you author a skill, in the order in which
they tend to come up.

## What a skill is

A skill is a folder with a `SKILL.md` file inside it. The file has a small
frontmatter block with a name and a description, and then a body written in
markdown. Claude Code reads the name and the description at the start of a
session, and when it thinks the skill is relevant it reads the body too. This
is a nice design, because it means you can keep a lot of procedural knowledge
around without paying for all of it in every conversation.

It is worth thinking about what that implies. Since the description is what the
model sees first, the description is doing a lot of work. A description that is
clear and specific is likely to be picked up when it should be, and a
description that is vague is likely to be missed. Many people write something
like "Helps with code" and then wonder why the skill never seems to fire.

## Writing the description

The description should probably say what the skill does and also when it is
meant to be used. You might want to include the kinds of words that a user
would use when asking for the task, because those are the words that will be in
the conversation. It is also a good idea to keep it reasonably short, since the
list of descriptions is always in context, although there is no need to obsess
over the exact number.

Some people like to start the description with "Use when", which is a
reasonable convention. Others write a sentence in the third person. Both can
work, and the important thing is that a reader can tell from the description
alone whether the skill applies to the situation in front of them.

## The body of the skill

The body is where the procedure goes. It is tempting to write a long document
that explains the background, the history of the problem, the reasons behind
each recommendation, and so on. That can be pleasant to read for a human, but
it is not always the best use of the context window, and the model may end up
skimming the important part.

A better approach is usually to write the steps that the agent should follow,
one after another, in the order in which they should happen. If a step has a
specific command or a specific format, it helps to show it. If there is a
particular output format that is expected, an example is often clearer than a
description of the example.

It is also worth remembering that the model is quite good at following
instructions and less good at inferring what you meant when you were vague. So
concrete instructions tend to work better than general principles, even though
general principles are easier to write.

## Length

There is a widespread advice that a skill should be under 500 lines, and that is
probably a sensible ceiling. Shorter is generally better, because the body of a
skill that has been loaded stays in the conversation for the rest of the
session. If your skill is getting long, you may want to consider whether some
of the material could live somewhere else.

## Support files

A skill folder can contain other files besides `SKILL.md`. You can put a
references folder next to it, or some scripts, or templates. If you do that,
you should mention them in the body so that the agent knows they exist, and you
should probably use a relative path when you refer to them. Keeping those
files in the same folder as the skill keeps everything together and makes the
skill easier to share.

If your skill runs scripts, it is a good idea to think about which tools the
skill is allowed to use. There is a frontmatter key for that. Similarly, if a
skill is meant to be invoked explicitly by the user rather than selected
automatically, there is a key for that too, and it is useful when the skill has
side effects.

## Sharing and installing

Skills can be shared as a repository, installed as a plugin, or copied into the
skills folder. When you install a skill written by someone else, it is worth
reading what it does before you use it, since a skill is a set of instructions
that the agent will follow. The same advice applies to scripts that come with
it.

## A few thoughts on examples

Examples are helpful. An example of the input and an example of the output make
it much easier for the model to match the format you have in mind, and they
also help a human reader understand what the skill produces. Not every skill
needs one, but a skill that produces a structured artifact almost certainly
does.

## Closing thoughts

Writing a good skill is mostly a matter of clarity. Say what the skill is for,
say when it applies, and say what the agent should do, in that order. Then read
it again as if you were the agent, and fix the parts that you had to guess at.
