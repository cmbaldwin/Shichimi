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

  # No cropped Seven clip for these. The player uses the live mannequin.
  NO_SOURCE = %w[knee_push_up dead_bug bird_dog standing_knee_crunch]

  test "every catalog exercise has a shared source loop, except the four with no clip" do
    Exercise.reload!
    assert_equal 209, Exercise.all.size
    Exercise.all.each do |ex|
      if NO_SOURCE.include?(ex.slug)
        assert_nil ex.video("female"), ex.slug
      else
        assert_equal "/videos/#{ex.clip}.mp4?v=#{Exercise.videos[ex.clip]}", ex.video("female")[:mp4], ex.slug
        assert_not Exercise.videos.key?("male/#{ex.slug}")
        assert_not Exercise.videos.key?("female/#{ex.slug}")
      end
    end
  end

  test "a move listed under two names plays one clip" do
    Exercise.reload!
    Exercise.same_clip.each do |other, slug|
      assert_equal Exercise.find(slug).video, Exercise.find(other).video, other
      assert_not Exercise.same_clip.key?(slug), "#{slug} must not point on to another clip"
    end
  end

  test "users pick a known figure" do
    assert_not users(:one).tap { it.figure = "robot" }.valid?
    assert users(:one).tap { it.figure = "female" }.valid?
  end
end
