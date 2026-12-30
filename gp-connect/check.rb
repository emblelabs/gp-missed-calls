# Only fixed public specification bytes and the repository's fictional example.
require 'digest'
require 'json'
require 'open3'
require 'yaml'

module DeskEvidence
  extend self
  class Stop < StandardError; end
  SPEC = 'https://orange.testlab.nhs.uk/swagger/v1/appointments/gpconnect-swagger.yaml'.freeze
  SPEC_SHA = 'bb4051a4693c8b1f6287b2b67ee7fd04bd140fec620c1d69dae32d4304d7c112'.freeze
  SAMPLE_SHA = 'c0b099d4fc485fa4b0b472e4b4e23caf233335ca24b1f69d6c960440187f131a'.freeze
  REPORT_SHA = '34f8d055a931ad0cbbc73296f4a5667c021eb18909caa8fb9b71c1f6f2308313'.freeze
  PROFILE = 'https://fhir.nhs.uk/STU3/StructureDefinition/GPConnect-Appointment-1'.freeze
  OPERATIONS = [['/Appointment', 'post'], ['/Appointment/{id}', 'put']].freeze

  def known(bytes, checksum)
    raise Stop, 'Source changed. Review its revision before comparing.' unless Digest::SHA256.hexdigest(bytes) == checksum
    bytes
  end

  def specification
    # Ignore curl configuration files. No redirect, credentials, request body or patient endpoint.
    data, _, status = Open3.capture3('curl', '-q', '--fail', '--silent', '--proto', '=https',
                                   '--max-time', '25', '--max-filesize', '131072', SPEC, binmode: true)
    raise Stop, 'The public contract could not be read.' unless status.success?
    YAML.safe_load(known(data, SPEC_SHA))
  end

  def appointments(doc)
    paths = doc.fetch('paths')
    raise Stop unless doc['swagger'] == '2.0' && doc.dig('info', 'version') == '1.2.7 - Appointment Management'
    examples = OPERATIONS.map do |path, method|
      inputs = paths.fetch(path).fetch(method).fetch('parameters').select { |p| p['in'] == 'body' }
      raise Stop unless inputs.size == 1
      inputs.first.fetch('schema').fetch('example')
    end
    examples.each do |record|
      raise Stop unless record['resourceType'] == 'Appointment' && record['status'] == 'booked'
      raise Stop unless record.dig('meta', 'profile') == [PROFILE]
      parties = record.fetch('participant')
      kinds = parties.map { |p| p.fetch('actor').fetch('reference').split('/').first }
      raise Stop unless kinds.sort == %w[Location Patient] && parties.all? { |p| p['status'] == 'accepted' }
      raise Stop unless record.fetch('contained').map { |r| r['resourceType'] } == ['Organization']
    end
    # Only operation and actor categories leave this function. Never copy fields from examples.
    {
      'booked_request_examples' => examples.size,
      'examples_with_accepted_Patient_and_Location' => examples.size,
      'Task_paths' => paths.keys.count { |key| key.split('/').include?('Task') },
      'ServiceRequest_paths' => paths.keys.count { |key| key.split('/').include?('ServiceRequest') }
    }
  end

  def fixtures
    sample = File.binread(File.join(__dir__, '../skills/fhir-referral-handoff/references/referrals.json'))
    report = File.binread(File.join(__dir__, '../referral-check/result.json'))
    [JSON.parse(known(sample, SAMPLE_SHA)), JSON.parse(known(report, REPORT_SHA))]
  end

  def referrals(bundle, report)
    raise Stop unless report['fixtureSha256'] == SAMPLE_SHA && bundle['type'] == 'collection'
    records = bundle.fetch('entry').map { |e| e.fetch('resource') }
    selected = ->(kind) { records.select { |row| row['resourceType'] == kind } }
    requests = selected.call('ServiceRequest').map { |r| "ServiceRequest/#{r.fetch('id')}" }
    booked = selected.call('Appointment').select { |a| a['status'] == 'booked' }
    by_request = booked.group_by { |a| a.fetch('basedOn').first.fetch('reference') }
    rows = report.fetch('rows')
    raise Stop unless rows.map { |r| r['request'] }.sort == requests.sort
    raise Stop unless (by_request.keys - requests).empty?
    rows.each do |r|
      ids = by_request.fetch(r['request'], []).map { |a| a.fetch('id') }
      raise Stop unless ids.sort == r.fetch('bookedIds').sort
    end
    clean = rows.count { |r| r.fetch('issues').empty? }
    raise Stop unless clean == report.fetch('passed')
    {
      'referrals' => requests.size,
      'booked_appointment_rows' => booked.size,
      'distinct_referrals_with_a_booking' => by_request.size,
      'referrals_with_exactly_one_booking' => by_request.values.count { |a| a.size == 1 },
      'referrals_passing_the_saved_desk_check' => clean
    }
  end

  def compare
    {
      'specification_sha256' => SPEC_SHA,
      'synthetic_collection_sha256' => SAMPLE_SHA,
      'desk_report_sha256' => REPORT_SHA,
      'gp_connect_stu3_request_examples' => appointments(specification),
      'separate_fictional_r4_export' => referrals(*fixtures)
    }
  end
end

if $PROGRAM_NAME == __FILE__
  begin
    raise DeskEvidence::Stop unless ARGV.empty?
    puts JSON.pretty_generate(DeskEvidence.compare)
  rescue StandardError
    warn 'Inconclusive. Check the pinned sources, public specification availability and local tools.'
    exit 2
  end
end
