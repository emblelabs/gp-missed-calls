# Offline controls. Never request the specification or read an external record.
require_relative 'check'

def expect(name)
  raise "Failed: #{name}" unless yield
  puts "PASS #{name}"
end

def rejects(name)
  expect(name) do
    begin
      yield
      false
    rescue DeskEvidence::Stop
      true
    end
  end
end

def synthetic
  paths = {}
  DeskEvidence::OPERATIONS.each do |path, method|
    parties = %w[Patient Location].map do |kind|
      {'actor' => {'reference' => "#{kind}/NEVER_COPY"}, 'status' => 'accepted'}
    end
    record = {
      'resourceType' => 'Appointment', 'status' => 'booked',
      'meta' => {'profile' => [DeskEvidence::PROFILE]},
      'contained' => [{'resourceType' => 'Organization'}],
      'participant' => parties, 'description' => 'NEVER_COPY'
    }
    params = [{'in' => 'body', 'schema' => {'example' => record}}]
    paths[path] = {method => {'parameters' => params}}
  end
  {'swagger' => '2.0', 'info' => {'version' => '1.2.7 - Appointment Management'}, 'paths' => paths}
end

def example(doc)
  doc.dig('paths', '/Appointment', 'post', 'parameters', 0, 'schema', 'example')
end

saved = JSON.parse(File.binread(File.join(__dir__, 'summary.json')))
expect('recorded source digests') do
  saved['specification_sha256'] == DeskEvidence::SPEC_SHA &&
    saved['synthetic_collection_sha256'] == DeskEvidence::SAMPLE_SHA &&
    saved['desk_report_sha256'] == DeskEvidence::REPORT_SHA
end
rejects('source drift stops the comparison') { DeskEvidence.known('changed', DeskEvidence::SPEC_SHA) }
expect('only counts leave the example reader') do
  result = DeskEvidence.appointments(synthetic)
  result == saved['gp_connect_stu3_request_examples'] && result.values.all? { |v| v.is_a?(Integer) }
end
rejects('a pending request is not evidence of booking') do
  doc = synthetic
  example(doc)['status'] = 'pending'
  DeskEvidence.appointments(doc)
end
rejects('a declined participant changes the evidence') do
  doc = synthetic
  example(doc)['participant'].first['status'] = 'declined'
  DeskEvidence.appointments(doc)
end
rejects('different specification profile') do
  doc = synthetic
  example(doc)['meta']['profile'] = ['other']
  DeskEvidence.appointments(doc)
end
expect('path counts change if new interfaces appear') do
  doc = synthetic
  doc['paths']['/Task/{id}'] = {}
  doc['paths']['/ServiceRequest'] = {}
  result = DeskEvidence.appointments(doc)
  result['Task_paths'] == 1 && result['ServiceRequest_paths'] == 1
end
expect('booking counts and desk outcome reproduce from both pinned local files') do
  result = DeskEvidence.referrals(*DeskEvidence.fixtures)
  result == saved['separate_fictional_r4_export'] && result.values == [8, 6, 5, 4, 2]
end
rejects('a report from another collection') do
  bundle, report = DeskEvidence.fixtures
  report['fixtureSha256'] = 'changed'
  DeskEvidence.referrals(bundle, report)
end
rejects('six bookings with different referral links') do
  bundle, report = DeskEvidence.fixtures
  visits = bundle.fetch('entry').map { |e| e.fetch('resource') }.select { |r| r['status'] == 'booked' }
  visits.first['basedOn'] = visits.last['basedOn']
  DeskEvidence.referrals(bundle, report)
end
