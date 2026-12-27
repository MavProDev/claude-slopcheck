package queue

import "encoding/json"

// memStore is a Store without a file, for testing the rules on their own.
type memStore struct {
	data *Data
}

func newMemStore() *memStore {
	return &memStore{data: &Data{NextID: 1}}
}

func (m *memStore) Lock() (func(), error) {
	return func() {}, nil
}

func (m *memStore) Load() (*Data, error) {
	raw, err := json.Marshal(m.data)
	if err != nil {
		return nil, err
	}
	var data Data
	return &data, json.Unmarshal(raw, &data)
}

func (m *memStore) Save(data *Data) error {
	m.data = data
	return nil
}
