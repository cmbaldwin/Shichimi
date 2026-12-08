# Static catalog (config/catalog/exercises.yml + motions/<slug>.yml). Not a DB table.
Exercise = Data.define(:slug, :name, :ja, :category, :impact, :level, :equipment, :floor, :sides,
                       :muscles, :cues, :easier, :harder, :met, :reference, :motion) do
  def self.categories = %w[cardio lower upper core]

  def self.all = @all ||= load_catalog
  def self.find(slug) = index.fetch(slug.to_s)
  def self.find_by(slug) = index[slug.to_s]
  def self.index = @index ||= all.index_by(&:slug)
  def self.slugs = index.keys
  def self.reload! = (@all = @index = @videos = nil)
  # Demo loops in public/videos/<slug>.mp4 (+ .webp poster): the Seven source cartoons.
  # A figure-specific file at public/videos/<figure>/<slug>.mp4 still wins when one exists.
  # key => content digest; the digest goes in the URL so Cloudflare and browsers (1-year cache) see a new file.
  def self.videos = @videos ||= Dir[Rails.public_path.join("videos/**/*.mp4")].to_h do |f|
    [ f.delete_prefix("#{Rails.public_path}/videos/").delete_suffix(".mp4"), Digest::MD5.file(f).hexdigest[0, 8] ]
  end

  def self.load_catalog
    dir = Rails.root.join("config/catalog")
    rows = YAML.load_file(dir.join("exercises.yml"))
    extra = dir.join("exercises_seven.yml")
    rows += YAML.load_file(extra) if extra.exist?
    rows.map do |h|
      motion_file = dir.join("motions/#{h["slug"]}.yml")
      motion = motion_file.exist? ? YAML.load_file(motion_file) : { "tempo" => 2, "keys" => [ {} ] }
      new(**members.to_h { [ it, nil ] }.merge(h.symbolize_keys.slice(*members)), motion: motion)
    end
  end

  def to_param = slug
  def low_impact? = impact == "low"
  # { mp4:, webp: } for the chosen figure, else the shared source loop, else nil.
  def video(figure = "male") = [ "#{figure}/#{slug}", slug ].find { Exercise.videos.key?(it) }&.then do |key|
    v = Exercise.videos[key]
    { mp4: "/videos/#{key}.mp4?v=#{v}", webp: "/videos/#{key}.webp?v=#{v}" }
  end
  def to_player(figure = "male") = { slug:, name:, category:, sides: !!sides, cues: Array(cues), video: video(figure), motion: motion.merge("category" => category) }
end
