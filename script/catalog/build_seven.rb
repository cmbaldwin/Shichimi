#!/usr/bin/env ruby
# Build config/catalog/exercises_seven.yml and seven_workouts.yml from the
# local Seven dump (not committed). Re-run after the dump changes:
#   ruby script/catalog/build_seven.rb
require "csv"
require "yaml"
require "fileutils"

ROOT = File.expand_path("../..", __dir__)
DUMP = File.expand_path("~/Dev/shichimi/seven-minute-workout-excercise-catalog")
DUMP = File.expand_path("seven-minute-workout-excercise-catalog", ROOT) unless Dir.exist?(DUMP)

OURS = YAML.load_file(File.join(ROOT, "config/catalog/exercises.yml"))
OUR_SLUGS = OURS.to_h { |h| [ h["slug"], h ] }

def norm(name)
  name.to_s.downcase.gsub("&", " and ").gsub(/[^a-z0-9]+/, " ").squeeze(" ").strip
end

ALIAS = {
  "push ups" => "push_up",
  "knee push ups" => "knee_push_up",
  "pike push ups" => "pike_push_up",
  "triceps dips" => "tricep_dip",
  "squats" => "squat",
  "sumo squats" => "sumo_squat",
  "lunges" => "lunge",
  "lateral lunges" => "lateral_lunge",
  "calf raises" => "calf_raise",
  "jumping jacks" => "jumping_jacks",
  "high knees running in place" => "high_knees",
  "mountain climbers" => "mountain_climbers",
  "burpees" => "burpees",
  "plank" => "plank",
  "side plank" => "side_plank",
  "shoulder taps" => "shoulder_taps",
  "crunches" => "crunch",
  "bicycle crunches" => "bicycle_crunch",
  "wall sit" => "wall_sit",
  "step ups" => "step_up",
  "shadow boxing" => "shadow_boxing",
  "glute bridge" => "glute_bridge",
  "bridge pose" => "glute_bridge",
  "hip raises" => "glute_bridge",
  "supermans" => "superman",
  "quadraplex" => "bird_dog",
  "supine bicycles" => "bicycle_crunch"
}.freeze

OUR_BY_NAME = OURS.to_h { |h| [ norm(h["name"]), h["slug"] ] }

SWITCH = YAML.load_file(File.join(ROOT, "config/catalog/side_switches.yml")).fetch("seven").to_set { |n| norm(n) }
ALTERNATING = YAML.load_file(File.join(ROOT, "config/catalog/side_switches.yml")).fetch("ours_already_alternating").to_set

def slug_for(name)
  key = norm(name)
  return ALIAS[key] if ALIAS[key]
  return OUR_BY_NAME[key] if OUR_BY_NAME[key]

  key.tr(" ", "_")
end

def category_for(name)
  n = norm(name)
  return "cardio" if n.match?(/jump|burpee|hop|skip|boxing|high knee|mountain|skater|rope|running|butt kicker|front kick|switch kick/)
  return "core" if n.include?("plank") || n.include?("crunch")
  return "lower" if n.match?(/squat|lunge|bridge|calf|glute|hip raise|thigh|hamstring|quad|pistol|donkey|hydrant|clam|deadlift|leg lift|leg raise|leg swing|leg extension|leg spreader/)
  return "core" if n.match?(/plank|crunch|sit up|boat|oblique|jackknife|v sit|dead bug|bird|hollow|bicycle|twist|rotation|windshield|flutter|scissor|six inch|beetle|table top/)
  return "upper" if n.match?(/push|press|dip|curl|row|shoulder|arm|chest|tricep|bicep/)
  return "core" if n.include?("stretch") && n.match?(/abdom|side|spine|oblique/)
  return "upper" if n.include?("stretch") && n.match?(/shoulder|bicep|tricep|chest|arm/)
  return "lower" if n.include?("stretch")
  "core"
end

def floor_for(name, category)
  n = norm(name)
  return false if n.match?(/standing|wall sit|shadow|jumping jack|high knee|boxing|step up|calf raise|arm circle|arm hauler/)
  return true if n.match?(/plank|crunch|bridge|stretch|floor|supine|sit|boat|dead bug|bird|donkey|hydrant|clam|flutter|scissor|bicycle|push up|push-up|dip/)
  return true if category == "core"
  false
end

def impact_for(name)
  norm(name).match?(/jump|burpee|hop|skip|jack|tuck|skater|sprint|tuck|plyo|360|180/) ? "high" : "low"
end

def cues_for(instructions)
  parts = instructions.to_s.split("/").map { |s| s.strip.gsub(/\s+/, " ") }.reject(&:empty?)
  cues = parts.map { |s| s.split.first(9).join(" ").sub(/[,.:;]$/, "") }.uniq
  fillers = [ "Move with control", "Breathe out on the effort", "Keep your joints soft", "Stop if a joint hurts" ]
  fillers.each { |f| cues << f if cues.size < 3 }
  cues.first(4)
end

def video_file(name, listed)
  stem = name.downcase.gsub("&", " and ").gsub(/[^a-z0-9]+/, "-").gsub(/^-|-$/, "")
  stem = "side-vs" if name == "Side V's"
  path = File.join(DUMP, "videos", "#{stem}.mov")
  return path if File.exist?(path)

  listed.find { |p| File.basename(p, ".mov").tr("-", " ") == norm(name).tr("_", " ") }
end

videos = Dir[File.join(DUMP, "videos", "*.mov")]
masters = CSV.read(File.join(DUMP, "exercises_master.csv"), headers: true)
steps = CSV.read(File.join(DUMP, "exercises.csv"), headers: true).group_by { |r| r["routine"] }
routines = CSV.read(File.join(DUMP, "routines.csv"), headers: true)

new_exercises = []
slug_of = {}
masters.each do |row|
  name = row["exercise"]
  slug = slug_for(name)
  slug_of[name] = slug
  next if OUR_SLUGS.key?(slug)

  cat = category_for(name)
  high = impact_for(name) == "high"
  new_exercises << {
    "slug" => slug,
    "name" => name,
    "category" => cat,
    "impact" => high ? "high" : "low",
    "level" => (name.match?(/Pistol|One Arm|360|One Leg/) ? 3 : 2),
    "equipment" => (row["instructions"].to_s.match?(/chair/i) ? "chair" : nil),
    "floor" => floor_for(name, cat),
    "sides" => SWITCH.include?(norm(name)) && !ALTERNATING.include?(slug),
    "muscles" => { "cardio" => %w[calves quadriceps glutes],
                   "lower" => %w[quadriceps glutes hamstrings],
                   "upper" => %w[shoulders chest triceps],
                   "core" => %w[abs obliques hip\ flexors] }.fetch(cat),
    "cues" => cues_for(row["instructions"]),
    "easier" => "Make the move smaller and slow down.",
    "harder" => "Add a short pause at the hardest point.",
    "met" => high ? 8.0 : (cat == "core" || name.include?("Stretch") ? 3.3 : 5.0),
    "example" => video_file(name, videos)
  }
end

missing_video = new_exercises.select { |h| h["example"].nil? }
abort "no example clip for #{missing_video.map { it["name"] }.join(", ")}" if missing_video.any?

FORMATS = {
  "classic" => [ 30, 10, 1, 10 ],
  "easy" => [ 30, 10, 1, 10 ],
  "sprint" => [ 20, 10, 1, 10 ],
  "forty_twenty" => [ 40, 10, 1, 10 ],
  "fifty_ten" => [ 50, 10, 1, 10 ],
  "tabata" => [ 20, 10, 2, 10 ],
  "double" => [ 30, 10, 2, 60 ]
}.freeze

def seconds(work, rest, rounds, round_rest, n)
  rounds * (n * work + (n - 1) * rest) + (rounds - 1) * round_rest
end

def pick_format(duration, n)
  exact = FORMATS.select { |_k, (w, r, rounds, rr)| seconds(w, r, rounds, rr, n) == duration }
  if exact.any?
    key = if exact.key?("classic") && n == 12 then "classic"
    elsif exact.key?("easy") && n == 11 then "easy"
    else
      exact.min_by { |_k, (_w, _r, rounds, _rr)| rounds }[0]
    end
    return [ key, 0 ]
  end
  one_round = FORMATS.reject { |_k, (_w, _r, rounds, _rr)| rounds > 1 }
  key, spec = one_round.min_by { |_k, (w, r, rounds, rr)| (seconds(w, r, rounds, rr, n) - duration).abs }
  [ key, seconds(*spec, n) - duration ]
end

taken = YAML.load_file(File.join(ROOT, "config/catalog/workouts.yml")).to_set { |h| h["slug"] }
workouts = []
notes = []
routines.each do |row|
  names = steps.fetch(row["routine"]).sort_by { |s| s["order"].to_i }.map { |s| s["exercise"] }
  slugs = names.map { |n| slug_of.fetch(n) }
  mins, secs = row["duration"].split(":").map(&:to_i)
  duration = mins * 60 + secs
  format, drift = pick_format(duration, slugs.size)
  base = row["routine"].downcase.gsub(/[^a-z0-9]+/, "-").gsub(/^-|-$/, "")
  slug = base
  slug = "seven-#{base}" while taken.include?(slug) || workouts.any? { |w| w["slug"] == slug }
  exs = slugs.map { |s| OUR_SLUGS[s] || new_exercises.find { |h| h["slug"] == s } }
  focus = if exs.all? { |e| e["impact"] == "low" }
    "quiet"
  elsif exs.none? { |e| e["floor"] }
    "standing"
  else
    cats = exs.map { |e| e["category"] }.uniq
    cats.size == 1 && %w[cardio lower upper core].include?(cats.first) ? cats.first : "full"
  end
  level = row["level"] == "Epic" || row["category"].to_s.include?("Lose Weight") ? 3 : (row["category"].to_s.include?("Get Started") ? 1 : 2)
  about = row["description"].to_s.strip
  about = "#{about} Seven routine, played in our #{format.tr("_", " ")} timing."
  about += " The original listing was #{row["duration"]}." if drift != 0
  workouts << {
    "slug" => slug, "name" => row["routine"], "format" => format, "level" => level,
    "focus" => focus, "exercises" => slugs, "about" => about
  }
  notes << [ row["routine"], format, drift, slugs.size ] if drift != 0
end

out_ex = File.join(ROOT, "config/catalog/exercises_seven.yml")
out_wo = File.join(ROOT, "config/catalog/seven_workouts.yml")
File.write(out_ex, new_exercises.map { |h| h.except("example") }.to_yaml)
File.write(out_wo, workouts.to_yaml)
map = masters.map { |r| [ r["exercise"], slug_of[r["exercise"]], video_file(r["exercise"], videos) ] }
File.write(File.join(ROOT, "tmp/seven_video_map.tsv"), map.map { |a| a.join("\t") }.join("\n") + "\n")
puts "new exercises #{new_exercises.size} workouts #{workouts.size} drifted #{notes.size}"
notes.each { |n| puts "  drift #{n.inspect}" }
