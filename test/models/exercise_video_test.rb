require "test_helper"

class ExerciseVideoTest < ActiveSupport::TestCase
  teardown { Exercise.reload! }

  test "prefers the chosen figure, falls back to the single render, else nil" do
    ex = Exercise.all.first
    Exercise.instance_variable_set(:@videos, { "female/#{ex.slug}" => "aa", ex.slug => "bb" })
    assert_equal({ mp4: "/videos/female/#{ex.slug}.mp4?v=aa", webp: "/videos/female/#{ex.slug}.webp?v=aa" }, ex.video("female"))
    assert_equal "/videos/#{ex.slug}.mp4?v=bb", ex.video("male")[:mp4]
    Exercise.instance_variable_set(:@videos, {})
    assert_nil ex.video("female")
    assert_nil ex.to_player("female")[:video]
  end

  # Seven source cartoons, one shared file. No close clip: the live mannequin.
  SOURCE = {
    "jumping_jacks" => "jumping-jacks", "high_knees" => "high-knees-running-in-place",
    "mountain_climbers" => "mountain-climbers", "burpees" => "burpees", "squat_jumps" => "plie-squat-jumps",
    "skater_hops" => "lateral-skaters", "step_up" => "step-ups", "shadow_boxing" => "shadow-boxing",
    "squat" => "squats", "wall_sit" => "wall-sit", "lunge" => "lunges", "lateral_lunge" => "lateral-lunges",
    "glute_bridge" => "bridge-pose", "calf_raise" => "calf-raises", "sumo_squat" => "plie-squats",
    "push_up" => "push-ups", "tricep_dip" => "triceps-dips", "push_up_rotation" => "push-ups-with-rotation",
    "pike_push_up" => "pike-push-ups", "shoulder_taps" => "shoulder-taps", "inchworm" => "hand-walkouts",
    "crunch" => "crunches", "plank" => "plank", "side_plank" => "side-plank",
    "bicycle_crunch" => "supine-bicycles", "superman" => "supermans"
  }
  NO_SOURCE = %w[knee_push_up dead_bug bird_dog standing_knee_crunch]

  test "app exercises use the shared seven source loop, or no video" do
    Exercise.reload!
    SOURCE.each_key do |slug|
      assert_equal "/videos/#{slug}.mp4?v=#{Exercise.videos[slug]}", Exercise.find(slug).video("female")[:mp4]
      assert Exercise.videos.key?(slug)
      assert_not Exercise.videos.key?("male/#{slug}")
      assert_not Exercise.videos.key?("female/#{slug}")
    end
    NO_SOURCE.each { |slug| assert_nil Exercise.find(slug).video("female") }
  end

  test "users pick a known figure" do
    assert_not users(:one).tap { it.figure = "robot" }.valid?
    assert users(:one).tap { it.figure = "female" }.valid?
  end
end
